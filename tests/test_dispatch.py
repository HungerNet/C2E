'''Tests for argument handling and value injection.'''

import asyncio
import json
import threading
import types

import pytest

from c2e import LiveCLI, command


class Recorder(LiveCLI):
    def __init__(self):
        super().__init__()
        self.out = []

    def safePrint(self, msg='', end='\n', write_buffer=True):
        self.out.append(str(msg))


@pytest.fixture
def cli():
    return Recorder()


@pytest.fixture
def deploy():
    '''Register a command with hyphenated options; return its recorded calls.'''
    calls = []

    @command('deploy')
    def handler(cli, target='staging'):
        calls.append((target, dry_run(), max_depth()))

    handler.flag('dry-run')(lambda value: value)
    handler.param('max-depth', type=int, default=1)(lambda value: value)
    return calls


def test_argv_accepts_unannotated_positionals(cli, deploy):
    cli.run_argv(['deploy', 'prod', '--dry-run', '--max-depth', '9'])
    cli.run_argv(['deploy'])
    assert deploy == [('prod', True, 9), ('staging', False, 1)]


@pytest.mark.parametrize('line', [
    'deploy prod --dry-run max-depth:9',
    'deploy prod --dry_run max_depth:9',
    'deploy prod --dry-run Max-Depth:9',
])
def test_prompt_matches_hyphenated_names(cli, deploy, line):
    cli.onecmd(line)
    assert deploy == [('prod', True, 9)]


def test_prompt_uses_handler_default(cli, deploy):
    cli.onecmd('deploy')
    assert deploy == [('staging', False, 1)]


@pytest.mark.parametrize('line, message', [
    ('deploy prod --dryrun', 'Unknown flag --dryrun'),
    ('deploy prod depth:3', 'Unknown parameter depth'),
    ('deploy prod max-depth:abc', "Invalid value 'abc' for max-depth (expected int)"),
    ('deploy prod extra', 'Unexpected argument extra'),
])
def test_prompt_rejects_bad_input(cli, deploy, line, message):
    cli.onecmd(line)
    assert deploy == []
    assert message in cli.out[0]


def test_prompt_supports_several_positionals(cli):
    calls = []

    @command('copy')
    def copy(cli, src, dst):
        calls.append((src, dst))

    cli.onecmd('copy a b')
    cli.onecmd('copy a')
    assert calls == [('a', 'b')]
    assert 'Missing argument dst' in cli.out[0]


def test_required_params_are_enforced(cli):
    calls = []

    @command('login')
    def login(cli, server):
        __args__ = '''
        main: api-token, [note]
        '''
        calls.append((server, api_token(), note()))

    login.param('api-token')(lambda value: value)
    login.param('note')(lambda value: value)

    cli.onecmd('login main')
    assert 'Missing required parameter api-token' in cli.out[0]
    with pytest.raises(SystemExit):
        cli.run_argv(['login', 'main'])
    assert calls == []

    cli.onecmd('login main api-token:x')
    cli.onecmd('login other')
    assert calls == [('main', 'x', None), ('other', None, None)]


def test_child_commands(cli):
    calls = []

    @command('server', namespace=True)
    def server(cli):
        pass

    @server.child('stop')
    def stop(cli, name):
        calls.append((name, force()))

    stop.flag('force')(lambda value: value)

    cli.onecmd('server stop web --force')
    cli.onecmd('server stop')
    cli.onecmd('server stop web --forec')
    assert calls == [('web', True)]
    assert 'Subcommand stop requires an argument' in cli.out[0]
    assert 'Unknown flag --forec' in cli.out[1]


def test_user_text_is_not_parsed_as_markup(cli):
    cli.onecmd('nope<foo>')
    assert 'Unknown command nope<foo>' in cli.out[0]


def test_module_globals_are_restored(cli):
    seen = []

    @command('export')
    def export(cli):
        seen.append((json(), json.dumps([1])))

    export.param('json', default='pretty')(lambda value: value)

    cli.onecmd('export')
    assert seen == [('pretty', '[1]')]
    assert isinstance(json, types.ModuleType)

    @command('broken')
    def broken(cli):
        raise ValueError(json())

    broken.param('json', default='x')(lambda value: value)
    with pytest.raises(ValueError):
        cli.onecmd('broken')
    assert isinstance(json, types.ModuleType)


def test_concurrent_and_nested_commands_keep_their_values(cli):
    barrier = threading.Barrier(2, timeout=5)
    seen = {}

    @command('work')
    def work(cli, name):
        barrier.wait()
        seen[name] = tag()
        barrier.wait()

    work.param('tag')(lambda value: value)

    threads = [
        threading.Thread(target=cli.onecmd, args=(f'work {n} tag:{n}',)) for n in 'ab'
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert seen == {'a': 'a', 'b': 'b'}
    assert 'tag' not in globals()

    order = []

    @command('outer')
    def outer(cli, depth):
        order.append(tag())
        if depth == '1':
            cli.onecmd('outer 0 tag:inner')
            order.append(tag())

    outer.param('tag')(lambda value: value)
    cli.onecmd('outer 1 tag:outer')
    assert order == ['outer', 'inner', 'outer']


def test_accessors_work_in_helpers_and_threads(cli):
    seen = []

    def helper():
        seen.append(level())

    @command('spawn')
    def spawn(cli):
        helper()
        thread = threading.Thread(target=helper)
        thread.start()
        thread.join()

    spawn.param('level', default='high')(lambda value: value)
    cli.onecmd('spawn')
    assert seen == ['high', 'high']


def test_async_handlers_run_from_sync_and_async_callers(cli):
    seen = []

    @command('fetch')
    async def fetch(cli):
        await asyncio.sleep(0)
        seen.append(size())

    fetch.param('size', type=int, default=1)(lambda value: value)

    cli.onecmd('fetch size:2')
    cli.run_argv(['fetch', '--size', '3'])

    async def main():
        await cli.onecmd('fetch size:4')

    asyncio.run(main())
    assert seen == [2, 3, 4]
