# 05 · Shell commands

This builds on [01–04](../README.md#track-1-the-basics): you can write complete commands.

## What you will build

A checksum tool that works both ways. In the shell, for scripts:

```bash
python checksum.py hash backup.zip --algorithm md5
```

And as a console when it is started without arguments:

```text
> hash backup.zip algorithm:md5
```

## Step 1: run one command

```python
cli = LiveCLI()
cli.run_argv(prog='checksum', description='File checksums')
```

`run_argv()` takes the arguments of your program, runs one command and returns. There is
nothing to change in the commands. Params are typed the way shells do it, `--algorithm md5`,
and `--help` works everywhere:

```text
usage: checksum hash [-h] [--algorithm ALGORITHM] [--short] path
```

## Step 2: choose the mode

```python
if len(sys.argv) == 1:
    asyncio.run(cli.run())
else:
    cli.run_argv(prog='checksum')
```

## Step 3: report failure

Scripts look at the exit code. `run_argv()` returns whatever the handler returned, so let
`verify` return `False` when the file does not match:

```python
result = cli.run_argv(prog='checksum')
sys.exit(1 if result is False else 0)
```

```bash
python checksum.py verify backup.zip 98ea6e4f... && echo "safe to restore"
```

Why `False`, and not an error number? Because a handler that returns a **true** value closes
the console. `False` means "failed" in the shell and changes nothing at the console.

## Complete program

```python
import asyncio
import hashlib
import sys
from pathlib import Path

from c2e import LiveCLI, command, enable_default_colors


def digest(path, algorithm='sha256'):
    return hashlib.new(algorithm, path.read_bytes()).hexdigest()


@command('hash')
def hash_file(cli, path: Path):
    '''Print the checksum of a file'''
    if not path.is_file():
        cli.safePrint(f'{path} is not a file')
        return False
    checksum = digest(path, algorithm())
    cli.safePrint(checksum[:12] if short() else checksum)


@hash_file.param('algorithm', default='sha256')
def _algorithm(value):
    '''sha256, sha1, md5, ...'''
    return value


@hash_file.flag('short')
def _short(value):
    '''Only the first 12 characters'''
    return value


@command('verify')
def verify(cli, path: Path, expected):
    '''Compare a file with its SHA-256 checksum'''
    if not path.is_file() or digest(path) != expected.lower():
        cli.safePrint(f'{path}: FAILED')
        return False
    cli.safePrint(f'{path}: OK')


def main():
    if sys.stdout.isatty():
        enable_default_colors()
    cli = LiveCLI()
    if len(sys.argv) == 1:
        asyncio.run(cli.run())
        return 0
    result = cli.run_argv(prog='checksum', description='File checksums')
    return 1 if result is False else 0


if __name__ == '__main__':
    sys.exit(main())
```

## How it works

```
"hash x.zip algorithm:md5"          ──► console parser ──┐
                                                         ├──► convert ──► hash_file(cli, Path('x.zip'))
["hash", "x.zip", "--algorithm", "md5"] ──► argparse ────┘
```

- Both ways share the registry, the conversion and `algorithm()`, so a handler cannot tell
  how it was started.
- Wrong arguments end the program with exit code 2, as shell users expect.
- `sys.stdout.isatty()` is false when the output goes to a file or a pipe. Colors would only
  add unreadable codes there.
- `help` and `exit` are console commands. In the shell, use `--help`.

## Next

Track 2: [06 · Your own console](../applications/06-custom-console.md).
