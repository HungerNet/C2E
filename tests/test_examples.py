'''Runs every program in examples/, each in its own process.'''

import hashlib
import re
import socket
import subprocess
import sys
from pathlib import Path

import pytest

EXAMPLES = Path(__file__).resolve().parent.parent / 'examples'


@pytest.fixture
def run(tmp_path):
    '''Return a function that runs an example with typed lines or arguments.'''

    def start(name, *args, lines=()):
        result = subprocess.run(
            [sys.executable, str(EXAMPLES / name), *args],
            input='\n'.join(lines), cwd=tmp_path,
            capture_output=True, text=True, timeout=30,
        )
        assert 'Traceback' not in result.stderr, result.stderr
        result.stdout = re.sub('\x1b\\[[0-9]*m', '', result.stdout)
        return result

    return start


def test_first_console(run):
    result = run('basics/01_first_console.py', lines=['hello "Ada Lovelace"', 'roll 1', 'roll many'])
    assert 'Hello, Ada Lovelace!' in result.stdout
    assert 'You rolled 1 out of 1' in result.stdout
    assert "Invalid value 'many' for sides (expected int)" in result.stdout


def test_params_and_flags(run, tmp_path):
    folder = tmp_path / 'files'
    folder.mkdir()
    for name, size in {'a.py': 30, 'b.txt': 20, '.c': 90}.items():
        (folder / name).write_bytes(b'x' * size)

    result = run('basics/02_params_and_flags.py', lines=[
        'largest files count:1', 'largest files --hidden', 'largest files extension:txt', 'largest count:0',
    ])
    listed = re.findall(r'^ +\d+  (\S+)$', result.stdout, re.MULTILINE)
    assert listed == ['a.py', '.c', 'a.py', 'b.txt', 'b.txt']
    assert "Invalid value '0' for count (expected positive)" in result.stdout


def test_subcommands(run):
    result = run('basics/03_subcommands.py', lines=[
        'task add Buy milk', 'task add "Fix the roof" priority:1', 'task done 1', 'task list',
        'task list --everything', 'task done 9',
    ])
    assert result.stdout.count('[ ] 2. Fix the roof (priority 1)') == 2
    assert result.stdout.count('[x] 1. Buy milk (priority 3)') == 1
    assert 'There is no task 9' in result.stdout


def test_help_and_metadata(run):
    result = run('basics/04_help_and_metadata.py', lines=[
        'deploy staging --skip-tests', 'deploy production', 'deploy production ticket:OPS-12',
        'deploy moon', 'help deploy production',
    ])
    assert 'tests:  skipped' in result.stdout
    assert 'Missing required parameter ticket' in result.stdout
    assert 'ticket: OPS-12' in result.stdout
    assert 'Unknown target moon' in result.stdout
    assert 'Usage: deploy production <ticket:str> [note:str]' in result.stdout


def test_shell_commands(run, tmp_path):
    program = 'basics/05_shell_commands.py'
    (tmp_path / 'data').write_bytes(b'data')
    checksum = hashlib.sha256(b'data').hexdigest()

    assert run(program, 'hash', 'data').stdout.strip() == checksum
    assert run(program, 'verify', 'data', checksum).returncode == 0
    assert run(program, 'verify', 'data', 'wrong').returncode == 1
    assert run(program, 'hash').returncode == 2

    result = run(program, lines=['verify data wrong', 'hash data algorithm:md5 --short'])
    assert 'FAILED' in result.stdout
    assert hashlib.md5(b'data').hexdigest()[:12] in result.stdout


def test_custom_console(run, tmp_path):
    result = run('applications/06_custom_console.py', lines=[
        'withdraw 500', 'withdraw 30', 'split 0', 'quit', 'balance',
    ])
    assert 'bank> Sorry: you only have 100' in result.stdout
    assert 'Here you go, 70 left' in result.stdout
    assert 'Error: ZeroDivisionError' in result.stdout
    assert 'You have' not in result.stdout  # nothing runs after quit
    assert 'Traceback' in (tmp_path / 'bank.log').read_text()


def test_background_jobs(run):
    result = run('applications/07_background_jobs.py', lines=[
        'remind tea Drink some tea every:0.05', 'jobs', 'wait 1', 'stop tea', 'jobs',
    ])
    assert '* Drink some tea' in result.stdout
    assert 'Stopped tea' in result.stdout
    assert 'Nothing is running' in result.stdout


def test_server_watcher(run):
    program = 'applications/09_server_watcher.py'
    # Bound but not listening, so nothing else can take the port of the "down" server.
    with socket.create_server(('127.0.0.1', 0)) as up, socket.socket() as down:
        down.bind(('127.0.0.1', 0))
        result = run(program, lines=[
            f'server add web 127.0.0.1 {up.getsockname()[1]}',
            f'server add db 127.0.0.1 {down.getsockname()[1]}',
            'watch every:60 timeout:5', 'check', 'server remove nope', 'unwatch',
        ])
        assert re.search(r'^web +up, \d+ ms$', result.stdout, re.MULTILINE)
        assert re.search(r'^db +DOWN$', result.stdout, re.MULTILINE)
        assert 'Sorry: there is no server called nope' in result.stdout
        assert 'Stopped' in result.stdout

        assert run(program, 'check', 'web').returncode == 0
        assert run(program, 'check').returncode == 1
        assert 'no server called nope' in run(program, 'check', 'nope').stderr
