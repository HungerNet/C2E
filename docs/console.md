# The console

`LiveCLI.run()` reads a line, runs it, and repeats until the user leaves.

```python
import asyncio

from c2e import LiveCLI

asyncio.run(LiveCLI().run())
```

It is a coroutine, so it can share an event loop with the rest of your application:

```python
async def main():
    await asyncio.gather(LiveCLI().run(), serve_requests())
```

Reading and running commands happens in worker threads, so the loop stays responsive. One
command runs at a time: the next line waits until it has finished. See [Async](async.md).

## Stopping

`run()` returns when

- the user types `exit` or presses Ctrl-D,
- a handler [returns a true value](commands.md#return-values),
- piped input ends, or
- `on_error()` returns a true value.

Cancelling the task that runs `run()` stops it too. Ctrl-C raises `KeyboardInterrupt`, as in
any Python program.

## Your application's state

Every handler receives the console, so a subclass is the place for whatever your commands
share:

```python
class App(LiveCLI):
    def __init__(self, database):
        super().__init__()
        self.database = database


@command('count')
def count(cli):
    '''Count the rows'''
    cli.safePrint(cli.database.count())
```

## A prompt

`run()` does not print a prompt. Add one where lines are read:

```python
class App(LiveCLI):
    prompt = 'app> '

    def read_line_raw(self):
        print(self.prompt, end='', flush=True)
        return super().read_line_raw()
```

Output that arrives while the user is typing appears in the middle of that line; the
prompt and the typed text are not redrawn.

## Output

`cli.safePrint(msg)` prints a message, and is the one place that all of C2E's own messages
go through. Print through it in your handlers, and overriding it redirects everything:

```python
class App(LiveCLI):
    def safePrint(self, msg='', end='\n', write_buffer=True):
        super().safePrint(msg, end, write_buffer)
        transcript.write(f'{msg}{end}')
```

`run()` prints an empty line after each command, with `write_buffer=False`.

### Output buffers

If your subclass has a `buffer` attribute, C2E also records the session in it. A buffer is
any object with

| Attribute | Description |
| --- | --- |
| `enabled` | record only while this is true |
| `captured` | a list that receives the lines |

Lines the user types are recorded too, except those that start with `view` or `clear`, so
that commands with those names can show and empty the buffer. Pass `write_buffer=False` to
print something without recording it.

## Echo

C2E shows characters as they are typed. If whatever the console is attached to already
does that, turn it off:

```python
class App(LiveCLI):
    echo = False
```

## Errors in commands

An exception in a handler does not end the console. By default `on_error()` prints
`Error: ValueError: ...` and logs the traceback to the `c2e` logger. Without a logging
setup Python prints that traceback to the terminal; send it to a file instead with

```python
import logging

logging.basicConfig(filename='app.log')
```

Override `on_error()` to decide for yourself. Return true to close the console:

```python
class App(LiveCLI):
    def on_error(self, line, exc):
        if isinstance(exc, ConnectionError):
            self.safePrint('Lost the connection, closing')
            return True
        return super().on_error(line, exc)
```

Only `run()` calls `on_error()`. From `onecmd()` and `run_argv()` the exception reaches
your own code. `SystemExit` and `KeyboardInterrupt` always end the program.

## Reading input in a command

A regular handler can call `input()`:

```python
@command('delete')
def delete(cli, name):
    '''Delete a file'''
    if input(f'Really delete {name}? ') == 'yes':
        ...
```

`input()` may swallow lines that were pasted or piped after its answer.

## Reference

| `LiveCLI` | Description |
| --- | --- |
| `await run()` | the interactive console |
| `onecmd(line)` | run one line of [console syntax](console-syntax.md), returns the handler's result |
| `run_argv(argv=None, *, prog='c2e', description=None, default_command=None)` | run one command with [shell arguments](shell-arguments.md) |
| `safePrint(msg='', end='\n', write_buffer=True)` | print a message |
| `on_error(line, exc)` | called by `run()` when a handler raises; return true to stop |
| `read_line_raw()` | read one line; raises `EOFError` at the end of the input |
| `echo` | show typed characters, `True` by default |

`LiveCLI` inherits from Python's `cmd.Cmd`, but `run()` does not use `prompt`, `intro`, `precmd()`,
`postcmd()` or `do_*` methods. Do not call `cmdloop()`: it does not stop at the end of the
input.
