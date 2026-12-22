import asyncio
import cmd
import codecs
import logging
import os
import select
import sys
import threading
import time
import unicodedata

try:
    import termios
    import tty
except ImportError:  # Windows
    import msvcrt
    termios = tty = None

from .dispatch import _error, dispatch, dispatch_argv

log = logging.getLogger('c2e')

# How often a blocked read checks whether the console is shutting down.
_POLL_SECONDS = 0.1


def _width(text):
    '''Number of terminal cells the text occupies.'''
    return sum(
        0 if unicodedata.combining(ch)
        else 2 if unicodedata.east_asian_width(ch) in 'WF'
        else 1
        for ch in text
    )


def _byte_reader(fd):
    '''Return a function for _read_line() that reads a file descriptor.'''
    decoder = codecs.getincrementaldecoder('utf-8')(errors='replace')

    def read():
        while True:
            # Windows can only poll sockets, so piped input simply blocks there.
            if termios and not select.select([fd], [], [], _POLL_SECONDS)[0]:
                return None
            # One byte at a time: whatever follows the line stays unread, so a
            # handler that calls input() still receives it. Note that input()
            # itself may buffer and discard lines pasted after its answer.
            try:
                data = os.read(fd, 1)
            except OSError:  # the terminal went away
                data = b''
            text = decoder.decode(data, final=not data)
            if text or not data:
                return text

    return read


def _windows_key():
    '''Read a key from the Windows console for _read_line().'''
    if not msvcrt.kbhit():
        time.sleep(0.02)
        return None
    key = msvcrt.getwch()
    # Arrow and function keys arrive as a pair. The first half can also be a
    # real letter (U+00E0), in which case nothing follows it.
    if key in '\x00\xe0' and msvcrt.kbhit():
        msvcrt.getwch()
        return None
    return '\x04' if key == '\x1a' else key  # Ctrl-Z ends input on Windows


class LiveCLI(cmd.Cmd):
    prompt = ''

    # Show typed characters. Turn off when the attached console echoes by itself.
    echo = True

    _c2e_loop = None
    _reader_stop = None

    def safePrint(self, msg='', end='\n', write_buffer=True):
        text = str(msg)
        if write_buffer and hasattr(self, 'buffer'):
            buf = self.buffer
            if getattr(buf, 'enabled', False) and text.strip():
                buf.captured.append(text.rstrip('\n'))
        print(text, end=end)

    def read_line_raw(self):
        '''Read one line, with basic editing. Raises EOFError at end of input.

        The terminal is put in cbreak rather than raw mode, so Ctrl-C still
        raises SIGINT and output printed meanwhile keeps its line breaks.
        '''
        fd = sys.stdin.fileno()
        interactive = os.isatty(fd)
        echo = self.echo and interactive and sys.stdout.isatty()
        if termios is None and interactive:
            return self._read_line(_windows_key, echo)

        read = _byte_reader(fd)
        if not interactive:
            return self._read_line(read, echo)

        old = termios.tcgetattr(fd)
        try:
            # TCSADRAIN keeps type-ahead and pasted lines; the default drops them.
            tty.setcbreak(fd, termios.TCSADRAIN)
            return self._read_line(read, echo)
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old)

    def _read_line(self, read, echo):
        '''Edit a line. `read` returns text, None after a pause, '' at the end.'''
        stop = self._reader_stop
        chars = []
        escape = ''

        def show(text):
            if echo:
                sys.stdout.write(text)
                sys.stdout.flush()

        def erase(count):
            for _ in range(min(count, len(chars))):
                cells = _width(chars.pop())
                show('\b' * cells + ' ' * cells + '\b' * cells)

        while True:
            if stop is not None and stop.is_set():
                raise EOFError
            text = read()
            if text is None:
                escape = ''  # a lone Esc press, not the start of a sequence
                continue
            if not text:
                if chars:
                    return ''.join(chars)
                raise EOFError

            for ch in text:
                if escape:
                    # Swallow arrow keys and similar: Esc [ ... final, Esc O x, Esc x
                    escape += ch
                    if len(escape) == 2 and ch in '[O':
                        continue
                    if escape[1] != '[' or '@' <= ch <= '~':
                        escape = ''
                elif ch in '\r\n':
                    show('\n')
                    return ''.join(chars)
                elif ch == '\x1b':
                    escape = ch
                elif ch == '\x04':  # Ctrl-D
                    if not chars:
                        raise EOFError
                elif ch in '\x7f\b':
                    erase(1)
                elif ch == '\x15':  # Ctrl-U
                    erase(len(chars))
                elif ch == '\t' or ch.isprintable():
                    ch = ' ' if ch == '\t' else ch
                    chars.append(ch)
                    show(ch)

    async def run(self):
        '''Read and run commands until one returns true or input ends.'''
        self._c2e_loop = asyncio.get_running_loop()
        self._reader_stop = stop_reading = threading.Event()
        try:
            while True:
                try:
                    line = await asyncio.to_thread(self.read_line_raw)
                except EOFError:
                    break
                line = line.strip()
                if not line:
                    continue

                buf = getattr(self, 'buffer', None)
                if buf is not None and getattr(buf, 'enabled', False):
                    if not line.startswith(("view", "clear")):
                        buf.captured.append(line)

                try:
                    stop = await asyncio.to_thread(self.onecmd, line)
                except Exception as exc:
                    stop = self.on_error(line, exc)
                self.safePrint("", write_buffer=False)
                if stop:
                    break
        finally:
            # Without this a cancelled run() leaves its reader thread blocked,
            # which keeps the process from exiting.
            stop_reading.set()
            self._c2e_loop = None

    def on_error(self, line, exc):
        '''Handle an exception raised by a command. Return true to stop run().'''
        _error(self, f'{type(exc).__name__}: {exc}')
        log.error('Command failed: %s', line.split()[0], exc_info=exc)

    def onecmd(self, line):
        return dispatch(self, line)

    def run_argv(self, argv=None, *, prog='c2e', description=None, default_command=None):
        """Run a one-shot command from process-style argv."""
        return dispatch_argv(
            self,
            argv,
            prog=prog,
            description=description,
            default_command=default_command,
        )
