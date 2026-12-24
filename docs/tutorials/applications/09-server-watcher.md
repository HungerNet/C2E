# 09 · Capstone: server watcher

This uses all previous tutorials. There is little new here; the point is how the pieces
combine into a real tool.

## What you will build

A console that watches whether your servers accept connections:

```text
watcher> server add web example.com 443
Saved web
watcher> server add db 10.0.0.5 5432
Saved db
watcher> check
web             up, 24 ms
db              DOWN
watcher> watch every:10
Checking every 10s
* web is up
* db is DOWN
```

And the same check for cron or a script, with an exit code:

```bash
python watcher.py check --timeout 2 || echo "something is down"
```

## Step 1: the console

`Watcher` combines the state of [03](../basics/03-subcommands.md) with the prompt and the errors of
[06](06-custom-console.md). It loads the servers from a JSON file and has two helpers:

- `save()` writes the file after every change;
- `find(name)` returns a server or raises `WatcherError`. Every command that takes a name can
  use it without checking anything itself.

The prompt is only printed when someone is typing, so `watcher < commands.txt` stays clean.

## Step 2: the work, without any C2E

`probe()` measures one connection and `probe_all()` measures all of them at the same time:

```python
results = await asyncio.gather(*(probe(*address, seconds) for address in servers.values()))
```

Neither knows about commands, so both are easy to test and to reuse.

## Step 3: the commands

- `server add | remove | list` are regular handlers: they only touch a dictionary and a file.
- `check` is `async def` and returns `False` when something is down, which becomes the exit
  code ([05](../basics/05-shell-commands.md)).
- `watch` starts a task and returns ([07](07-background-jobs.md)). It copies `every()` and
  `timeout()` first.

`check` and `watch` both have a `timeout`. The decorators stack, so it is written once:

```python
@check.param('timeout', type=float, default=5.0)
@watch.param('timeout', type=float, default=5.0)
def _timeout(value):
    '''Seconds before a server counts as down'''
    return value
```

## Step 4: both ways to start it

`main()` chooses the console or the shell. A `WatcherError` goes to `on_error()` in the
console, but `run_argv()` lets it through, so `main()` catches it there.

## Complete program

```python
import asyncio
import json
import logging
import sys
import time
from pathlib import Path

from c2e import LiveCLI, command, enable_default_colors


class WatcherError(Exception):
    '''A problem to show to the user, not a bug.'''


class Watcher(LiveCLI):
    prompt = 'watcher> '

    def __init__(self, path):
        super().__init__()
        self.path = Path(path)
        self.servers = json.loads(self.path.read_text()) if self.path.exists() else {}
        self.watching = None

    def save(self):
        self.path.write_text(json.dumps(self.servers, indent=2))

    def find(self, name):
        if name not in self.servers:
            raise WatcherError(f'there is no server called {name}')
        return self.servers[name]

    def read_line_raw(self):
        if sys.stdin.isatty():
            print(self.prompt, end='', flush=True)
        return super().read_line_raw()

    def on_error(self, line, exc):
        if isinstance(exc, WatcherError):
            self.safePrint(f'Sorry: {exc}')
            return False
        return super().on_error(line, exc)


async def probe(host, port, seconds):
    '''Return the connection time in milliseconds, or None if it fails.'''
    started = time.perf_counter()
    try:
        _, writer = await asyncio.wait_for(asyncio.open_connection(host, port), seconds)
    except (OSError, asyncio.TimeoutError):
        return None
    writer.close()
    return (time.perf_counter() - started) * 1000


async def probe_all(servers, seconds):
    results = await asyncio.gather(*(probe(*address, seconds) for address in servers.values()))
    return dict(zip(servers, results))


async def watch_loop(cli, seconds, limit):
    '''Print a line whenever a server goes up or down.'''
    known = {}
    while True:
        for name, ms in (await probe_all(dict(cli.servers), limit)).items():
            up = ms is not None
            if known.get(name) != up:
                cli.safePrint(f'* {name} is {"up" if up else "DOWN"}')
            known[name] = up
        await asyncio.sleep(seconds)


@command('server', namespace=True)
def server(cli):
    '''Manage the list of servers'''


@server.child('add')
def server_add(cli, name, host, port: int):
    '''Add a server, or change its address'''
    cli.servers[name] = [host, port]
    cli.save()
    cli.safePrint(f'Saved {name}')


@server.child('remove')
def server_remove(cli, name):
    '''Forget a server'''
    cli.find(name)
    del cli.servers[name]
    cli.save()
    cli.safePrint(f'Removed {name}')


@server.child('list')
def server_list(cli):
    '''Show every server'''
    for name, (host, port) in cli.servers.items():
        cli.safePrint(f'{name:15} {host}:{port}')


@command('check')
async def check(cli, name=None):
    '''Check one server, or all of them'''
    servers = {name: cli.find(name)} if name else cli.servers
    results = await probe_all(servers, timeout())
    for server_name, ms in results.items():
        cli.safePrint(f'{server_name:15} {"DOWN" if ms is None else f"up, {ms:.0f} ms"}')
    if None in results.values():
        return False


@command('watch')
async def watch(cli):
    '''Report changes in the background'''
    if cli.watching:
        raise WatcherError('already watching, use "unwatch" first')
    seconds = every()
    cli.watching = asyncio.create_task(watch_loop(cli, seconds, timeout()))
    cli.safePrint(f'Checking every {seconds:g}s')


@watch.param('every', type=float, default=30.0)
def _every(value):
    '''Seconds between checks'''
    return value


@check.param('timeout', type=float, default=5.0)
@watch.param('timeout', type=float, default=5.0)
def _timeout(value):
    '''Seconds before a server counts as down'''
    return value


@command('unwatch')
async def unwatch(cli):
    '''Stop reporting changes'''
    if not cli.watching:
        raise WatcherError('not watching')
    cli.watching.cancel()
    cli.watching = None
    cli.safePrint('Stopped')


def main():
    if sys.stdout.isatty():
        enable_default_colors()
    cli = Watcher('servers.json')

    if len(sys.argv) == 1:
        logging.basicConfig(filename='watcher.log')
        asyncio.run(cli.run())
        return 0

    try:
        result = cli.run_argv(prog='watcher', description='Watch your servers')
    except WatcherError as exc:
        print(f'Sorry: {exc}', file=sys.stderr)
        return 1
    return 1 if result is False else 0


if __name__ == '__main__':
    sys.exit(main())
```

## How it works

```
         console                             shell
            │                                  │
      Watcher.run()                     Watcher.run_argv()
            └───────────────┬──────────────────┘
                       check(cli)
                            │
        ┌───────────────────┼────────────────────┐
  cli.servers          probe_all()          return False
  (your state)         (your logic)     (exit code in the shell)
```

- `add` takes the host and the port as two arguments. A single `example.com:443` would be read
  as a param at the console, unless the user quotes it.
- `watch_loop()` works on `dict(cli.servers)`, a copy. `server remove` runs in a worker thread
  and may change the original at any time.
- When the console closes, `asyncio.run()` cancels the watch task by itself.
- `watch` makes no sense from the shell: the program ends when the command returns, and the
  task with it. For that, run `check` from cron.

## Where to go from here

- Watch more than a port. In `probe()` you could ask
  [CalagoAPI](https://github.com/HungerNet/CalagoAPI) for a game server's state: its
  `AsyncPanel` runs on the same event loop.
- Write the tests, with the `RecordingConsole` of [08](08-testing.md).
- The [reference guides](../../README.md) cover the options that the tutorials left out.
