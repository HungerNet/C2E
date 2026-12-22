'''Tests for LiveCLI.run() and line reading that need no terminal.'''

import asyncio
import subprocess
import sys

import pytest

from c2e import LiveCLI, command, core


def test_piped_stdin(app):
    result = subprocess.run(
        [sys.executable, app], input='say a\nsay b',
        capture_output=True, text=True, timeout=10,
    )
    assert result.returncode == 0, result.stderr
    assert 'GOT a' in result.stdout and 'GOT b' in result.stdout
    assert 'CLEAN EXIT' in result.stdout


class Scripted(LiveCLI):
    def __init__(self, *lines):
        super().__init__()
        self.lines = list(lines)
        self.out = []

    def read_line_raw(self):
        if not self.lines:
            raise EOFError
        return self.lines.pop(0)

    def safePrint(self, msg='', end='\n', write_buffer=True):
        self.out.append(str(msg))


def test_loop_survives_failing_commands(caplog):
    calls = []

    @command('boom')
    def boom(cli):
        raise ValueError('bad <tag>')

    @command('ok')
    def ok(cli):
        calls.append('ok')

    cli = Scripted('boom', 'nope<foo>', 'ok')
    asyncio.run(cli.run())
    assert calls == ['ok']
    assert any('ValueError: bad <tag>' in line for line in cli.out)
    assert caplog.records[0].exc_info[0] is ValueError


def test_async_handler_runs_on_the_application_loop():
    seen = []

    @command('go')
    async def go(cli):
        await asyncio.sleep(0)
        seen.append(asyncio.get_running_loop())

    async def main():
        await Scripted('go', 'go').run()
        return asyncio.get_running_loop()

    loop = asyncio.run(main())
    assert seen == [loop, loop]


def test_builtin_exit_stops_the_loop():
    calls = []

    @command('after')
    def after(cli):
        calls.append('after')

    cli = Scripted('exit --help', 'exit', 'after')
    asyncio.run(cli.run())
    assert calls == []
    assert 'Commands:' in cli.out[0]
    assert cli.lines == ['after']


class FakeWindowsConsole:
    def __init__(self, keys):
        self.keys = list(keys)

    def kbhit(self):
        return bool(self.keys)

    def getwch(self):
        return self.keys.pop(0)


@pytest.mark.parametrize('keys, line', [
    ('say hi\r', 'say hi'),
    ('abx\bc\r', 'abc'),
    ('a\x00Hb\xe0Kc\r', 'abc'),
])
def test_windows_keys(monkeypatch, keys, line):
    monkeypatch.setattr(core, 'msvcrt', FakeWindowsConsole(keys), raising=False)
    assert LiveCLI()._read_line(core._windows_key, echo=False) == line


def test_windows_ctrl_z_ends_input(monkeypatch):
    monkeypatch.setattr(core, 'msvcrt', FakeWindowsConsole('\x1a'), raising=False)
    with pytest.raises(EOFError):
        LiveCLI()._read_line(core._windows_key, echo=False)
