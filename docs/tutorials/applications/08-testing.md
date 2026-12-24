# 08 · Testing

This builds on [06](06-custom-console.md) and [07](07-background-jobs.md). You need
`pip install pytest`.

## What you will build

Tests for a small stock-keeping console, `stock.py`. They need no terminal and take
milliseconds. This is the program:

```python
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
```

The `if __name__ == '__main__'` matters here: a test imports this file, which must not start
the console.

## Step 1: catch the output

All output goes through `safePrint()`, including C2E's own messages. Replace it:

```python
class RecordingConsole(StockConsole):
    def __init__(self):
        super().__init__()
        self.output = []

    def safePrint(self, msg='', end='\n', write_buffer=True):
        self.output.append(str(msg))
```

## Step 2: run one line

`onecmd()` runs a line exactly as if it had been typed:

```python
def test_one_line():
    cli = RecordingConsole()
    cli.onecmd('receive apples 5')
    assert cli.stock == {'apples': 5}
    assert cli.output == ['apples: 5']
```

`ship` is an `async def` command, and `onecmd()` runs it to its end just the same. In an
async test, where a loop is already running, write `await cli.onecmd('ship apples')`.

## Step 3: wrong input

```python
def test_wrong_input_is_reported():
    cli = RecordingConsole()
    cli.onecmd('receive apples many')
    assert cli.stock == {}
    assert "Invalid value 'many' for amount (expected int)" in cli.output[0]
```

Compare with `in`: if the program enables colors, the message contains color codes.

## Step 4: a whole session

To test the console itself, feed `run()` a list of lines. `EOFError` tells it that the input
has ended:

```python
def read_line_raw(self):
    if not self.lines:
        raise EOFError
    return self.lines.pop(0)
```

## Complete program

`test_stock.py`, next to `stock.py`:

```python
import asyncio

import pytest

from stock import StockConsole


class RecordingConsole(StockConsole):
    '''Runs scripted lines and keeps the output, without a terminal.'''

    def __init__(self, *lines):
        super().__init__()
        self.lines = list(lines)
        self.output = []

    def read_line_raw(self):
        if not self.lines:
            raise EOFError
        return self.lines.pop(0)

    def safePrint(self, msg='', end='\n', write_buffer=True):
        self.output.append(str(msg))


def test_one_line():
    cli = RecordingConsole()
    cli.onecmd('receive apples 5')
    assert cli.stock == {'apples': 5}
    assert cli.output == ['apples: 5']


@pytest.mark.parametrize('line, left', [
    ('ship apples', 4),
    ('ship apples amount:3', 2),
    ('ship apples amount:9', 5),
    ('ship apples amount:9 --force', -4),
])
def test_ship(line, left):
    cli = RecordingConsole()
    cli.stock['apples'] = 5
    cli.onecmd(line)
    assert cli.stock['apples'] == left


def test_wrong_input_is_reported():
    cli = RecordingConsole()
    cli.onecmd('receive apples many')
    assert cli.stock == {}
    assert "Invalid value 'many' for amount (expected int)" in cli.output[0]


def test_shell_arguments():
    cli = RecordingConsole()
    cli.stock['apples'] = 5
    assert cli.run_argv(['ship', 'apples', '--amount', '2']) is None
    assert cli.run_argv(['ship', 'apples', '--amount', '9']) is False
    with pytest.raises(SystemExit):
        cli.run_argv(['ship', 'apples', '--amount', 'many'])


def test_whole_session():
    cli = RecordingConsole('receive pears 2', 'ship pears', 'exit', 'ship pears')
    asyncio.run(cli.run())
    assert cli.stock == {'pears': 1}
    assert cli.lines == ['ship pears']  # nothing runs after exit
```

```bash
pytest
```

## How it works

- Exceptions in a handler pass through `onecmd()`, so `pytest.raises(...)` works. Only
  `run()` catches them.
- `run_argv(['ship', ...])` takes a list instead of the real command line. Wrong arguments
  raise `SystemExit`.
- Commands live in one registry per process, and importing `stock` fills it. State lives in
  the console, so a new `RecordingConsole()` gives each test a clean start. That is one more
  reason to keep state on `cli` and not in global variables.
- To test the logic without the command around it, move it into a normal function. A
  decorated handler cannot be called directly.

## Next

[09 · Capstone: server watcher](09-server-watcher.md): put everything together.
