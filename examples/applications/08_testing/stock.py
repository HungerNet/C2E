'''
Tutorial 08: the program that test_stock.py tests.

    python examples/applications/08_testing/stock.py
'''
import asyncio

from c2e import LiveCLI, command


class StockConsole(LiveCLI):
    def __init__(self):
        super().__init__()
        self.stock = {}


@command('receive')
def receive(cli, item, amount: int = 1):
    '''Add items to the stock'''
    cli.stock[item] = cli.stock.get(item, 0) + amount
    cli.safePrint(f'{item}: {cli.stock[item]}')


@command('ship')
async def ship(cli, item):
    '''Take items out of the stock'''
    left = cli.stock.get(item, 0) - amount()
    if left < 0 and not force():
        cli.safePrint(f'Not enough {item}')
        return False
    cli.stock[item] = left
    cli.safePrint(f'{item}: {left}')


@ship.param('amount', type=int, default=1)
def _amount(value):
    '''How many to ship'''
    return value


@ship.flag('force')
def _force(value):
    '''Allow the stock to go below zero'''
    return value


if __name__ == '__main__':
    asyncio.run(StockConsole().run())
