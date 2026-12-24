# 01 · First console

This is the starting point: you need Python 3.10+ and nothing else.

## What you will build

A console with two commands. C2E adds `help`, `exit` and the error messages.

```text
> hello "Ada Lovelace"
Hello, Ada Lovelace!
> roll 20
You rolled 6 out of 20
> roll many
Error: Invalid value 'many' for sides (expected int)
```

## Step 1: install

```bash
pip install c2e
```

## Step 2: write a command

```python
from c2e import command


@command('hello')
def hello(cli, name='world'):
    '''Greet someone'''
    cli.safePrint(f'Hello, {name}!')
```

- `@command('hello')` registers the function under the name users type.
- `cli` is the console that runs the command. Every handler gets it first.
- The other arguments are what the user types. `name` has a default, so it is optional.
- The docstring becomes the description in `help`.

## Step 3: ask for a number

```python
import random


@command('roll')
def roll(cli, sides: int = 6):
    '''Roll a die'''
    cli.safePrint(f'You rolled {random.randint(1, sides)} out of {sides}')
```

What users type is text. The annotation `int` makes C2E convert it, and refuse anything
that is not a number before your code runs.

## Step 4: start the console

```python
import asyncio

from c2e import LiveCLI, enable_default_colors

enable_default_colors()
asyncio.run(LiveCLI().run())
```

`LiveCLI().run()` reads and runs lines until the user types `exit` or presses Ctrl-D.

## Complete program

```python
import asyncio
import random

from c2e import LiveCLI, command, enable_default_colors


@command('hello')
def hello(cli, name='world'):
    '''Greet someone'''
    cli.safePrint(f'Hello, {name}!')


@command('roll')
def roll(cli, sides: int = 6):
    '''Roll a die'''
    cli.safePrint(f'You rolled {random.randint(1, sides)} out of {sides}')


if __name__ == '__main__':
    enable_default_colors()
    print('Type "help" for the commands, "exit" to leave.')
    asyncio.run(LiveCLI().run())
```

Try `help`, `help roll`, `hello Ada Lovelace` without quotes, and `helo`.

## How it works

```
"roll 20" ──► split into words ──► find "roll" ──► check and convert ──► roll(cli, 20)
```

- `@command` stores the function in a registry that every `LiveCLI` uses. That is why you
  never pass your commands to `LiveCLI()`.
- Wrong input is reported, never ignored. `hello Ada Lovelace` answers
  `Error: Unexpected argument Lovelace`, because `hello` takes one name. Quotes make the two
  words one argument.
- `cli.safePrint()` works like `print()`. It becomes useful when you want to redirect or
  record output, as in [08](../applications/08-testing.md).
- Without `enable_default_colors()` everything works the same, in plain text.

## Next

[02 · Params and flags](02-params-and-flags.md): named options such as `count:5` and `--hidden`.
