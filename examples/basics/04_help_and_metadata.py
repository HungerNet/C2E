'''
Tutorial 04: help screens and argument metadata. A deploy command (it only prints).

    python examples/basics/04_help_and_metadata.py
'''
import asyncio

from c2e import LiveCLI, command, enable_default_colors, set_colors


@command('deploy')
def deploy(cli, target):
    '''Deploy the application'''
    __args__ = '''
    staging: [note], [--skip-tests]
    production: ticket, [note]
    '''
    if target not in deploy.args_meta:
        cli.safePrint(f'Unknown target {target}, use one of: {", ".join(deploy.args_meta)}')
        return
    if target == 'production' and skip_tests():
        cli.safePrint('Tests cannot be skipped for production')
        return

    cli.safePrint(f'Deploying to {target}')
    if ticket():
        cli.safePrint(f'  ticket: {ticket()}')
    if note():
        cli.safePrint(f'  note:   {note()}')
    cli.safePrint(f'  tests:  {"skipped" if skip_tests() else "passed"}')


@deploy.param('ticket')
def _ticket(value):
    '''The approved change ticket'''
    return value


@deploy.param('note')
def _note(value):
    '''A line for the deploy log'''
    return value


@deploy.flag('skip-tests')
def _skip_tests(value):
    '''Deploy without running the tests'''
    return value


if __name__ == '__main__':
    enable_default_colors()
    set_colors(heading='bold gold', command='bold green')
    asyncio.run(LiveCLI().run())
