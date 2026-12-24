# Getting started

## Install

```bash
pip install c2e
```

C2E needs Python 3.10 or newer and runs on Linux, macOS and Windows. Its only dependency
is MapRes, which does the color formatting.

## Your first program

Save this as `app.py`:

```python
import asyncio

from c2e import LiveCLI, command, enable_default_colors


@command('greet')
def greet(cli, name, times: int = 1):
    '''Greet someone'''
    for _ in range(times):
        cli.safePrint(f'Hello, {name}!')


enable_default_colors()
asyncio.run(LiveCLI().run())
```

Run `python app.py` and type:

```text
greet Ada 2
help
exit
```

`help` and `exit` are built in. The console also ends on Ctrl-D (Ctrl-Z on Windows).

## Or as a shell command

The same commands work with normal shell arguments. Replace the last line with:

```python
LiveCLI().run_argv(prog='app')
```

```bash
python app.py greet Ada 2
```

See [Shell arguments](shell-arguments.md).

## The pieces

```
@command('greet')          registers a command: a CommandSpec
├── handler arguments      positional arguments, converted to their annotations
├── @greet.param('...')    named values         console: name:value    shell: --name value
├── @greet.flag('...')     on/off switches      console: --name        shell: --name
└── @greet.child('...')    subcommands, each with its own arguments, params and flags

LiveCLI                    runs commands
├── run()                  the interactive console (async)
├── onecmd(line)           one line of console syntax
└── run_argv(argv)         one command with shell arguments
```

Commands are registered globally, in one registry per process. `LiveCLI` is the object
every handler receives as its first argument, conventionally named `cli`. Subclass it to
hold your application's state or to change how the console behaves.

## Everything you can import

| Name | Purpose |
| --- | --- |
| `LiveCLI` | the [console](console.md) |
| `command(name, namespace=False)` | registers a [command](commands.md) |
| `enable_default_colors()`, `set_colors(**styles)` | [colors](help-and-colors.md#colors) |
| `dispatch(cli, line)` | what `LiveCLI.onecmd()` calls |
| `dispatch_argv(cli, argv=None, *, prog='c2e', description=None, default_command=None)` | what `LiveCLI.run_argv()` calls |

Next: [Commands](commands.md), or follow the [tutorials](tutorials/README.md).
