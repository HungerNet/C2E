'''
Tutorial 07: async commands and background work. Repeating reminders.

    python examples/applications/07_background_jobs.py
'''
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
