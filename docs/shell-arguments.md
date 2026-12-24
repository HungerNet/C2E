# Shell arguments

`run_argv()` runs a single command with normal shell arguments, using the same commands as
the console:

```python
from c2e import LiveCLI, command


@command('greet')
def greet(cli, name: str):
    '''Greet someone'''
    cli.safePrint(f'{greeting()}, {name}!')


@greet.param('greeting', default='Hello')
def _greeting(value):
    '''What to say'''
    return value


if __name__ == '__main__':
    LiveCLI().run_argv(prog='example')
```

```bash
python example.py greet Ada --greeting Welcome
```

| Argument | Default | Description |
| --- | --- | --- |
| `argv` | `sys.argv[1:]` | the arguments, as a list |
| `prog` | `'c2e'` | the program name in usage and error messages |
| `description` | none | text for `--help` |
| `default_command` | none | the command to run when the arguments do not start with one |

## Differences from the console

Python's `argparse` reads the arguments, so shell conventions apply:

| | Console | Shell |
| --- | --- | --- |
| params | `quality:90` | `--quality 90` or `--quality=90` |
| wrong input | prints a message, the console goes on | prints usage to stderr, exits with code 2 |
| help | `help`, `resize --help` | `--help`, `resize --help` |
| help for [documented values](argument-metadata.md) | `help deploy production` | not available |
| `help` and `exit` commands | built in | only if you define them |
| exceptions in a handler | go to `on_error()` | reach your code |
| option names | hyphens and underscores are the same | as registered, but may be shortened if unambiguous |

C2E's colors do not apply to `argparse`'s messages.

## A default command

With `default_command='greet'`, the command's name becomes optional:

```python
LiveCLI().run_argv(prog='example', default_command='greet')
```

```bash
python example.py Ada
```

`example.py --help` still lists every command. If the first argument is also the name of a
command, that command runs.

## Exit codes

`run_argv()` returns what the handler returned; it never exits by itself after a command
that ran. Turn the result into an exit code:

```python
import sys


@command('verify')
def verify(cli, path):
    '''Check a file'''
    if not intact(path):
        cli.safePrint(f'{path} is damaged')
        return False


if __name__ == '__main__':
    result = LiveCLI().run_argv(prog='example')
    sys.exit(1 if result is False else 0)
```

`False` is a good choice for "failed": unlike a true value it does not
[close the console](commands.md#return-values) when the same command is typed there.

## Both in one program

```python
if len(sys.argv) > 1:
    LiveCLI().run_argv(prog='example')
else:
    asyncio.run(LiveCLI().run())
```

[Tutorial 05](tutorials/basics/05-shell-commands.md) builds such a program.

`async def` commands work here too, in an event loop of their own that ends with the
command. If you call `run_argv()` or `onecmd()` while a loop is already running, an async
command returns an awaitable: `await cli.run_argv([...])`.
