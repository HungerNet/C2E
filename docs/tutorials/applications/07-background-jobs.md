# 07 · Background jobs

This builds on [06](06-custom-console.md) and assumes that you have seen `async` and `await`.

## What you will build

Reminders that repeat while you go on using the console:

```text
> remind tea Drink some tea every:5
Reminding you every 5s
> jobs
tea
* Drink some tea
* Drink some tea
> stop tea
Stopped tea
```

## Step 1: an async command

```python
@command('wait')
async def wait(cli, seconds: float):
    '''Do nothing for a while; reminders keep coming'''
    await asyncio.sleep(seconds)
```

Just write `async def`. The console waits for the command, but the rest of your program
keeps running meanwhile.

## Step 2: start a task

To give the console back at once, start a task and return:

```python
@command('remind')
async def remind(cli, name, *words):
    '''Repeat a reminder in the background'''
    seconds = every()  # read it now: the name is gone once this handler returns
    cli.jobs[name] = asyncio.create_task(repeat(cli, ' '.join(words) or name, seconds))
```

The first line is the important one. `every()` exists while `remind` runs. The task goes on
after that, so it gets the value as an argument. Calling `every()` inside `repeat()` would
fail with a `NameError`.

## Step 3: stop it

```python
job = cli.jobs.pop(name, None)
job.cancel()
```

Keeping the task in `cli.jobs` makes this possible. It also keeps the task alive: Python may
discard a running task that nothing refers to.

## Complete program

```python
import asyncio

from c2e import LiveCLI, command, enable_default_colors


class ReminderConsole(LiveCLI):
    def __init__(self):
        super().__init__()
        self.jobs = {}


async def repeat(cli, text, seconds):
    while True:
        await asyncio.sleep(seconds)
        cli.safePrint(f'* {text}')


@command('remind')
async def remind(cli, name, *words):
    '''Repeat a reminder in the background'''
    if name in cli.jobs:
        cli.safePrint(f'{name} is already running')
        return
    seconds = every()  # read it now: the name is gone once this handler returns
    cli.jobs[name] = asyncio.create_task(repeat(cli, ' '.join(words) or name, seconds))
    cli.safePrint(f'Reminding you every {seconds:g}s')


@remind.param('every', type=float, default=10.0)
def _every(value):
    '''Seconds between reminders'''
    return value


@command('jobs')
def jobs(cli):
    '''List the running reminders'''
    cli.safePrint(', '.join(cli.jobs) or 'Nothing is running')


@command('stop')
async def stop(cli, name):
    '''Stop a reminder'''
    job = cli.jobs.pop(name, None)
    if job is None:
        cli.safePrint(f'{name} is not running')
        return
    job.cancel()
    cli.safePrint(f'Stopped {name}')


@command('wait')
async def wait(cli, seconds: float):
    '''Do nothing for a while; reminders keep coming'''
    await asyncio.sleep(seconds)


async def main():
    cli = ReminderConsole()
    try:
        await cli.run()
    finally:
        for job in cli.jobs.values():
            job.cancel()


if __name__ == '__main__':
    enable_default_colors()
    asyncio.run(main())
```

## How it works

```
event loop       run() ........ remind() ........ repeat() ........ repeat() ...
                   │                ▲
worker threads     └─ read a line ──┘   jobs(), every other regular handler
```

- Reading the keyboard blocks, so C2E does it in a worker thread. That is what leaves the
  event loop free for your tasks.
- `async def` handlers run on the event loop. Regular handlers run in a worker thread.
- `stop` could do its work without `await`, yet it is `async def`: `job.cancel()` must be
  called on the loop's thread. `jobs` only reads names, so a regular function is fine.
- A slow blocking call belongs in a regular handler. In an `async def` handler it would stop
  every reminder.
- The `finally` in `main()` cancels what is still running when the user leaves.
- A reminder that arrives while you type appears in the middle of your line. What you typed
  is not lost.

More: [Async](../../async.md).

## Next

[08 · Testing](08-testing.md): check commands without typing them.
