# Commands

## Register a command

```python
from c2e import command


@command('copy')
def copy(cli, source, target='backup'):
    '''Copy a file'''
    cli.safePrint(f'{source} -> {target}')
```

- The first argument is always the `LiveCLI` that runs the command.
- The first line of the docstring is the description in [help](help-and-colors.md).
- Names are case-sensitive and may contain hyphens: `@command('list-users')`.
- Registering a name again replaces the earlier command.

The registry is filled when the decorators run, so import every module that defines
commands before you start the console:

```python
import asyncio

from c2e import LiveCLI

import myapp.file_commands      # registers its commands
import myapp.user_commands

asyncio.run(LiveCLI().run())
```

`@command` replaces the function with a `CommandSpec`, which is what gives you
`copy.param`, `copy.flag` and `copy.child`. It is not callable. To share code between
commands, put it in a normal function.

## Arguments

| Handler | Users type |
| --- | --- |
| `def copy(cli, source)` | exactly one argument |
| `def copy(cli, source, target='backup')` | one or two; the default fills in the second |
| `def copy(cli, *files)` | any number, including none |
| `def copy(cli, target, *files)` | at least one |

Missing and extra arguments are [reported](errors.md) and the handler does not run.
Arguments with spaces need [quotes](console-syntax.md#quotes).

Keyword-only arguments (after `*`) are never filled in, so they need a default. Use a
[param](params-and-flags.md) for named values.

## Conversion

Arguments arrive as text and are converted to their annotation:

```python
from pathlib import Path


@command('resize')
def resize(cli, image: Path, scale: float = 1.0, keep: bool = True):
    '''Resize an image'''
```

| Annotation | Result |
| --- | --- |
| none, `str` | the text as typed |
| `int`, `float`, `Path`, ... | the type called with the text |
| `bool` | `true`/`false`, `yes`/`no`, `y`/`n`, `on`/`off`, `1`/`0`, in any case |
| an `Enum` class | the member with that **value** |
| `int \| None`, `Optional[int]` | converted as `int` |
| any other callable, e.g. `date.fromisoformat` | its result |
| other unions, `list[int]`, `Literal[...]`, `list`, `dict`, ... | the text as typed |

- If the conversion raises, the user sees `Invalid value 'abc' for scale (expected float)`.
- With `*files: Path`, every value is converted.
- Defaults are for you to give in the right type: write `scale: float = 1.0`, not `'1.0'`.

## Subcommands

```python
@command('user', namespace=True)
def user(cli):
    '''Manage users'''


@user.child('add')
def add_user(cli, name, admin: bool = False):
    '''Add a user'''
    cli.safePrint(f'Added {name}')


@user.child('remove')
def remove_user(cli, name):
    '''Remove a user'''
    cli.safePrint(f'Removed {name}')
```

```text
user add ada yes
user remove ada
user --help
```

- Children have their own arguments, params, flags and metadata.
- A command with children only groups them: its own handler never runs. It still
  provides the name and the description.
- `namespace=True` tells readers of your code that the command is a group. It does not
  change how the command behaves; adding a child is what makes it a group.
- There is one level of children. A child cannot have children of its own.

## Return values

**A handler that returns a true value closes the console.** That is how you write your
own `quit`:

```python
@command('quit')
def quit_console(cli):
    '''Close the console'''
    return True
```

Return nothing (or a false value) from every other command. Watch out for handlers that
end in `return some_function()`.

`onecmd()` and `run_argv()` hand the return value to their caller, which is useful for
[exit codes](shell-arguments.md#exit-codes) and [tests](tutorials/applications/08-testing.md).

## Reference

| `CommandSpec` | Description |
| --- | --- |
| `param(name, type=str, default=None)` | decorator, registers a [param](params-and-flags.md) |
| `flag(name)` | decorator, registers a [flag](params-and-flags.md#flags) |
| `child(name)` | decorator, registers a subcommand and returns its `ChildSpec` |
| `name`, `desc` | the command's name and description |
| `func` | the original handler |
| `params`, `flags`, `children` | what is registered, by name (hyphens in param and flag names become underscores) |
| `args_meta` | the parsed [argument metadata](argument-metadata.md) |

A `ChildSpec` has the same members, except `child()` and `children`, plus `parent`.
