'''
Tutorial 05: one program, usable from the shell and as a console. File checksums.

    python examples/basics/05_shell_commands.py hash README.md --algorithm md5
    python examples/basics/05_shell_commands.py
'''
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
