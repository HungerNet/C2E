'''
Tutorial 08: tests for the commands in stock.py.

    pytest examples/applications/08_testing
'''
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
