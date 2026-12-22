import pytest

from c2e.colors import enable_default_colors
from c2e.dsl import COMMANDS

# Unknown <tags> only fail once maps are registered, as in a real application.
enable_default_colors()


@pytest.fixture(autouse=True)
def isolated_commands():
    '''Give every test its own command registry.'''
    saved = dict(COMMANDS)
    COMMANDS.clear()
    yield
    COMMANDS.clear()
    COMMANDS.update(saved)


# A complete program for tests that run C2E in a separate process.
APP = '''
import asyncio, sys
from c2e import LiveCLI, command

@command('say')
def say(cli, *words):
    print('GOT', '|'.join(words), flush=True)

@command('ask')
def ask(cli):
    print('ANSWER', input(), flush=True)

@command('quit')
def quit_(cli):
    return True

class App(LiveCLI):
    echo = 'noecho' not in sys.argv
    def read_line_raw(self):
        if not getattr(self, 'ready', False):
            self.ready = True
            print('READY', flush=True)
        return super().read_line_raw()

async def main():
    async def ticker():
        await asyncio.sleep(0.4)
        print('tick1\\ntick2', flush=True)
    task = asyncio.create_task(ticker()) if 'tick' in sys.argv else None
    await App().run()
    print('CLEAN EXIT', flush=True)

asyncio.run(main())
'''


@pytest.fixture
def app(tmp_path):
    # A real file: before Python 3.13, @command cannot read `python -c` source.
    path = tmp_path / 'app.py'
    path.write_text(APP)
    return str(path)
