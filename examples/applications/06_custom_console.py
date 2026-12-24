'''
Tutorial 06: your own LiveCLI, with a prompt, short error messages and a log file.

    python examples/applications/06_custom_console.py
'''
import asyncio
import logging

from c2e import LiveCLI, command, enable_default_colors


class BankError(Exception):
    '''A problem to show to the user, not a bug.'''


class BankConsole(LiveCLI):
    prompt = 'bank> '

    def __init__(self):
        super().__init__()
        self.balance = 100

    def read_line_raw(self):
        print(self.prompt, end='', flush=True)
        return super().read_line_raw()

    def on_error(self, line, exc):
        if isinstance(exc, BankError):
            self.safePrint(f'Sorry: {exc}')
            return False
        return super().on_error(line, exc)


@command('balance')
def balance(cli):
    '''Show the balance'''
    cli.safePrint(f'You have {cli.balance}')


@command('withdraw')
def withdraw(cli, amount: int):
    '''Take money out'''
    if amount > cli.balance:
        raise BankError(f'you only have {cli.balance}')
    cli.balance -= amount
    cli.safePrint(f'Here you go, {cli.balance} left')


@command('split')
def split(cli, people: int):
    '''Divide the balance (try 0 to see an unexpected error)'''
    cli.safePrint(f'{cli.balance // people} each')


@command('quit')
def quit_console(cli):
    '''Close the bank'''
    cli.safePrint('Goodbye')
    return True


if __name__ == '__main__':
    logging.basicConfig(filename='bank.log', format='%(asctime)s %(name)s %(message)s')
    enable_default_colors()
    asyncio.run(BankConsole().run())
