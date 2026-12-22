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
