'''
Tutorial 01: a console with two commands.

    python examples/basics/01_first_console.py
'''
import asyncio
import random

from c2e import LiveCLI, command, enable_default_colors


@command('hello')
def hello(cli, name='world'):
    '''Greet someone'''
    cli.safePrint(f'Hello, {name}!')


@command('roll')
def roll(cli, sides: int = 6):
    '''Roll a die'''
    cli.safePrint(f'You rolled {random.randint(1, sides)} out of {sides}')


if __name__ == '__main__':
    enable_default_colors()
    print('Type "help" for the commands, "exit" to leave.')
    asyncio.run(LiveCLI().run())
