'''Tests for the interactive loop, using a real pseudo-terminal.'''

import os
import select
import signal
import subprocess
import sys
import time

import pytest

pty = pytest.importorskip('pty')  # not available on Windows


class Terminal:
    def __init__(self, app, *args):
        self.master, slave = pty.openpty()
        self.process = subprocess.Popen(
            [sys.executable, '-X', 'faulthandler', app, *args],
            stdin=slave, stdout=slave, stderr=slave,
            preexec_fn=self._own_terminal,
            env={k: v for k, v in os.environ.items() if k != 'PYTHONUNBUFFERED'},
        )
        os.close(slave)
        self.output = ''
        self.expect('READY\r\n')
        time.sleep(0.2)  # let it switch the terminal mode
        self.output = ''

    @staticmethod
    def _own_terminal():
        import fcntl
        import termios
        os.setsid()
        fcntl.ioctl(0, termios.TIOCSCTTY, 0)

    def send(self, text):
        os.write(self.master, text.encode())

    def expect(self, text, timeout=10):
        deadline = time.monotonic() + timeout
        while text not in self.output:
            left = deadline - time.monotonic()
            assert left > 0, f'{text!r} not in {self.output!r}'
            if not self.read(left):
                assert text in self.output, self.output

    def read(self, timeout):
        '''Collect output that arrives in time. Return false once it has ended.'''
        if select.select([self.master], [], [], timeout)[0]:
            try:
                data = os.read(self.master, 4096)
            except OSError:
                return False
            self.output += data.decode(errors='replace')
            return bool(data)
        return True

    def wait(self, timeout=10):
        '''Return the exit code, reading output meanwhile as a terminal would.

        On macOS a process cannot finish exiting while its output is unread.
        '''
        deadline = time.monotonic() + timeout
        while self.process.poll() is None:
            if time.monotonic() > deadline:
                self.process.send_signal(signal.SIGABRT)  # prints every thread's stack
                stop = time.monotonic() + 2
                while time.monotonic() < stop and self.read(0.1):
                    pass
                pytest.fail(f'still running after {timeout}s:\n{self.output}')
            if not self.read(0.05):
                time.sleep(0.05)
        return self.process.returncode

    def close(self):
        if self.process.poll() is None:
            self.process.kill()
        os.close(self.master)
        self.process.wait()


@pytest.fixture
def terminal(app):
    opened = []

    def start(*args):
        opened.append(Terminal(app, *args))
        return opened[-1]

    yield start
    for item in opened:
        item.close()


def test_editing_and_echo(terminal):
    t = terminal()
    t.send('say abx\x7fc \x1b[A\x1b[1;5Cé漢\x7f\r')
    t.expect('GOT abc|é\r\n')
    assert t.output.startswith('say abx\b \bc é漢\b\b  \b\b\r\n')
    t.send('junk\x15say ok\r')
    t.expect('GOT ok\r\n')


def test_echo_can_be_disabled(terminal):
    t = terminal('noecho')
    t.send('say hi\r')
    t.expect('GOT hi\r\n')
    assert t.output.startswith('GOT hi')


def test_pasted_commands_are_kept(terminal):
    t = terminal()
    t.send('say one\rsay two\rsay three\r')
    t.expect('GOT one')
    t.expect('GOT two')
    t.expect('GOT three')


def test_handler_can_read_a_pasted_answer(terminal):
    # Nothing follows the answer: input() may buffer, and so consume, any lines
    # pasted after the one it returns.
    t = terminal()
    t.send('ask\rblue\r')
    t.expect('ANSWER blue')


def test_ctrl_d_exits_cleanly(terminal):
    t = terminal()
    t.send('\x04')
    t.expect('CLEAN EXIT')
    assert t.wait() == 0


@pytest.mark.parametrize('how', ['key', 'signal'])
def test_interrupt_ends_the_process(terminal, how):
    t = terminal()
    if how == 'key':
        t.send('\x03')
    else:
        t.process.send_signal(signal.SIGINT)
    assert t.wait() != 0
    assert 'KeyboardInterrupt' in t.output


def test_background_output_keeps_line_breaks(terminal):
    t = terminal('tick')
    t.expect('tick1\r\ntick2\r\n')
