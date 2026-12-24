'''
Tutorial 02: arguments, params and flags. Lists the largest files of a folder.

    python examples/basics/02_params_and_flags.py
'''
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
