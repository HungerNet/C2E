# 02 · Params and flags

This builds on [01](01-first-console.md): you can write commands with arguments.

## What you will build

A command that lists the largest files of a folder, with options to tune it:

```text
> largest src count:3
     10933  c2e/dispatch.py
      7359  c2e/dsl.py
      7203  c2e/core.py
9 files
> largest "my files"
my files is not a folder
```

## Step 1: a param

An argument is identified by its position. A **param** has a name, and users type
`name:value` wherever they like:

```python
@largest.param('count', type=int, default=5)
def _count(value):
    '''How many files to list'''
    return value
```

In the handler, `count()` returns the value:

```python
for path in files[:count()]:
    ...
```

You call the name from the decorator, `count`. The function under it is called `_count` to
keep the two apart: it receives the converted value and returns what `count()` gives you.

## Step 2: a flag

A **flag** is on or off, and users type `--name`:

```python
@largest.flag('hidden')
def _hidden(value):
    '''Include files that start with a dot'''
    return value
```

`hidden()` is `True` if the user typed `--hidden`.

## Step 3: clean up a value

The function may change the value. This one accepts `py` as well as `.py`:

```python
@largest.param('extension')
def _extension(value):
    '''Only files that end in this, e.g. py'''
    return value and '.' + value.lstrip('.')
```

Without a `default`, a param is `None` when it was not typed.

## Step 4: refuse a value

`count:0` makes no sense. `type` can be any function that takes the text, and raising an
error in it refuses the value:

```python
def positive(text):
    '''Convert to an int above zero. Raising refuses the value.'''
    number = int(text)
    if number < 1:
        raise ValueError(text)
    return number
```

```text
> largest count:0
Error: Invalid value '0' for count (expected positive)
```

## Complete program

```python
import asyncio
from pathlib import Path

from c2e import LiveCLI, command, enable_default_colors


def positive(text):
    '''Convert to an int above zero. Raising refuses the value.'''
    number = int(text)
    if number < 1:
        raise ValueError(text)
    return number


@command('largest')
def largest(cli, folder: Path = Path('.')):
    '''List the largest files of a folder'''
    if not folder.is_dir():
        cli.safePrint(f'{folder} is not a folder')
        return

    files = [path for path in folder.rglob('*') if path.is_file()]
    if not hidden():
        files = [path for path in files if not path.name.startswith('.')]
    if extension():
        files = [path for path in files if path.suffix == extension()]

    files.sort(key=lambda path: path.stat().st_size, reverse=True)
    for path in files[:count()]:
        cli.safePrint(f'{path.stat().st_size:>10}  {path.relative_to(folder).as_posix()}')
    cli.safePrint(f'{len(files)} files')


@largest.param('count', type=positive, default=5)
def _count(value):
    '''How many files to list'''
    return value


@largest.param('extension')
def _extension(value):
    '''Only files that end in this, e.g. py'''
    return value and '.' + value.lstrip('.')


@largest.flag('hidden')
def _hidden(value):
    '''Include files that start with a dot'''
    return value


if __name__ == '__main__':
    enable_default_colors()
    asyncio.run(LiveCLI().run())
```

## How it works

- While `largest` runs, C2E places `count`, `extension` and `hidden` in your module. When
  the command ends they are gone again. Two commands can therefore both have a `count`.
- Hyphens become underscores: a flag `'dry-run'` is read with `dry_run()`.
- The annotation `folder: Path` converts the argument to a `Path`.
- Typos are caught: `largest --hiden` answers `Error: Unknown flag --hiden`.
- Because `name:value` means a param, text like `localhost:8080` needs quotes to be an
  argument. URLs and Windows paths do not. All rules:
  [Console syntax](../../console-syntax.md).

## Next

[03 · Subcommands](03-subcommands.md): commands made of two words.
