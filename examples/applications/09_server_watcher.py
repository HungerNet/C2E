'''
Tutorial 09, the capstone: watch whether servers accept connections.

    python examples/applications/09_server_watcher.py
    python examples/applications/09_server_watcher.py check --timeout 2
'''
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
