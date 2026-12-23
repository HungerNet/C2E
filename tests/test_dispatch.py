'''Tests for argument handling and value injection.'''

import asyncio
import json
import re
import subprocess
import sys
import threading
import types

import pytest

from c2e import LiveCLI, command, set_colors
from c2e.dsl import parse_line
from c2e.text import STYLES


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


@pytest.mark.parametrize('line, pos, params', [
    ('x "a b" c', ['a b', 'c'], {}),
    ("x 'say \"hi\"' ''", ['say "hi"', ''], {}),
    ("x don't stop", ["don't", 'stop'], {}),
    ('x "unclosed text', ['"unclosed', 'text'], {}),
    ('x note:"a b" n:1', [], {'note': 'a b', 'n': '1'}),
    ('x https://e.com/a?b=c:d', ['https://e.com/a?b=c:d'], {}),
    ('x C:\\dir 12:30 "--raw" "k:v"', ['C:\\dir', '12:30', '--raw', 'k:v'], {}),
    ('x link:https://e.com', [], {'link': 'https://e.com'}),
])
def test_line_syntax(line, pos, params):
    parsed = parse_line(line)
    assert (parsed.sub, parsed.pos, parsed.params, parsed.flags) == ('x', pos, params, {})


@pytest.mark.parametrize('run', [
    lambda cli, *words: cli.onecmd(' '.join(words)),
    lambda cli, *words: cli.run_argv(list(words)),
])
def test_values_are_converted_the_same_way(cli, run):
    calls = []

    @command('conv')
    def conv(cli, n: int, on: bool, size: 'float | None' = None, *rest: int):
        calls.append((n, on, size, rest))

    run(cli, 'conv', '5', 'no')
    run(cli, 'conv', '5', 'yes', '1.5', '7', '8')
    assert calls == [(5, False, None, ()), (5, True, 1.5, (7, 8))]


def test_invalid_positional_is_reported(cli):
    @command('num')
    def num(cli, n: int):
        raise AssertionError('must not run')

    cli.onecmd('num abc')
    assert "Invalid value 'abc' for n (expected int)" in cli.out[0]


def test_bool_params_and_custom_converters(cli):
    calls = []

    @command('set')
    def set_(cli):
        calls.append((on(), letters()))

    set_.param('on', type=bool, default=True)(lambda value: value)
    set_.param('letters', type=list, default=[])(lambda value: value)

    cli.onecmd('set on:false letters:ab')
    cli.run_argv(['set', '--on', 'false', '--letters', 'ab'])
    cli.onecmd('set on:maybe')
    assert calls == [(False, ['a', 'b'])] * 2
    assert "Invalid value 'maybe' for on (expected bool)" in cli.out[0]


def test_flag_functions_apply_everywhere(cli):
    calls = []

    @command('f')
    def f(cli):
        calls.append((loud(), plain(), empty()))

    f.flag('loud')(lambda on: 'LOUD' if on else 'quiet')

    @f.flag('plain')
    def _plain():
        pass

    @f.flag('empty')
    def _empty(value):
        '''Only declares the flag'''

    cli.onecmd('f --loud --plain --empty')
    cli.run_argv(['f', '--loud', '--plain', '--empty'])
    cli.onecmd('f')
    assert calls == [('LOUD', True, True)] * 2 + [('quiet', False, False)]


def test_same_name_for_positional_and_param(cli):
    calls = []

    @command('col')
    def col(cli, name):
        calls.append((name, other()))

    col.param('name', default='D')(lambda value: value)
    col.param('other', default='O')(lambda value: value)
    cli.run_argv(['col', 'A'])
    assert calls == [('A', 'O')]


def test_children_named_like_spec_attributes(cli):
    calls = []

    @command('ns')
    def ns(cli):
        pass

    for name in ('params', 'desc', 'func', 'start'):
        ns.child(name)(lambda cli, name=name: calls.append(name))

    cli.onecmd('ns params')
    cli.onecmd('ns --help')
    assert calls == ['params']
    assert 'start' in cli.out[0]
    assert ns.start.name == 'start'


def test_percent_in_descriptions(cli, capsys):
    @command('pct')
    def pct(cli):
        '''Use 50% of (it)'''

    @pct.param('limit')
    def _limit(value):
        '''Limit in % of total'''

    for argv in (['--help'], ['pct', '--help']):
        with pytest.raises(SystemExit) as stop:
            cli.run_argv(argv)
        assert stop.value.code == 0
    output = capsys.readouterr().out
    assert 'Use 50% of (it)' in output and 'Limit in % of total' in output


def test_args_block_formats():
    @command('one')
    def one(cli, a=None):
        __args__ = '''x: [p], --f'''
        y = 1
        return y

    @command('two')
    def two(cli, a=None):
        __args__ = """x: p
        y
        """

    assert list(one.args_meta) == ['x']
    assert one.args_meta['x'].params == ['p'] and one.args_meta['x'].flags == ['f']
    assert list(two.args_meta) == ['x', 'y']


def test_command_without_source(cli):
    seen = []
    exec(
        "@command('ex')\ndef ex(cli, a): seen.append(a)\n",
        {'command': command, 'seen': seen},
    )
    cli.onecmd('ex 1')
    assert seen == ['1']


def test_default_command_without_arguments(cli):
    calls = []

    @command('main')
    def main(cli, a='none'):
        calls.append(a)

    cli.run_argv([], default_command='main')
    cli.run_argv(['x'], default_command='main')
    assert calls == ['none', 'x']


def test_help_screens(cli):
    @command('srv')
    def srv(cli):
        '''Manage <servers>'''

    @srv.child('stop')
    def stop(cli, which):
        '''Stop one'''
        __args__ = '''
        web: max-wait, [note], --now
        '''

    @stop.param('max-wait', type=int, default=3)
    def _wait(value):
        '''Seconds <n> to wait'''

    stop.flag('now')(lambda value: value)

    for line in ('help', 'help srv', 'srv stop --help', 'help srv stop web', 'help nope'):
        cli.onecmd(line)
    plain = [re.sub('\x1b\\[[0-9]*m', '', text) for text in cli.out]
    assert 'srv: Manage <servers>' in plain[0] and 'exit: Close the console' in plain[0]
    assert 'Usage: srv <child>' in plain[1]
    assert 'Usage: srv stop <arg> [params] [--flags]' in plain[2]
    assert 'max-wait (type=int, default=3): Seconds <n> to wait' in plain[2]
    assert 'Usage: srv stop web <max-wait:int> [note:str] [--flags]' in plain[3]
    assert plain[4] == 'Error: Unknown command nope'
    assert not any('\0' in text or '\\' in text or 'of the server' in text for text in plain)


def test_help_lists_several_arguments(cli):
    @command('copy')
    def copy(cli, src, dst='.', *more):
        pass

    cli.onecmd('copy --help')
    assert 'Usage: copy <src> [dst] [more...]' in re.sub('\x1b\\[[0-9]*m', '', cli.out[0])


def test_applications_can_replace_builtins(cli):
    calls = []

    @command('exit')
    def exit_(cli):
        calls.append('exit')

    assert cli.onecmd('exit') is None
    assert calls == ['exit']


def test_control_characters_are_not_printed(cli):
    cli.onecmd('nope\x1b]0;owned\x07')
    assert '\\x1b]0;owned\\x07' in cli.out[0]


def test_messages_are_plain_without_color_maps():
    code = "from c2e import LiveCLI; LiveCLI().onecmd('nope<b>')"
    result = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True)
    assert result.stdout == 'Error: Unknown command nope<b>\n', result.stderr


def test_messages_are_plain_when_maps_have_no_colors():
    code = (
        'from mapres import setGlobalMaps; '
        "setGlobalMaps({'name': 'x'}); "
        "from c2e import LiveCLI; LiveCLI().onecmd('nope<b>')"
    )
    result = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True)
    assert result.stdout == 'Error: Unknown command nope<b>\n', result.stderr


@pytest.fixture
def styles():
    saved = dict(STYLES)
    yield
    STYLES.update(saved)


def test_colors_can_be_changed(cli, styles):
    @command('go')
    def go(cli):
        '''Leave'''

    cli.onecmd('go --help')
    set_colors(command='italic gold', heading='')
    cli.onecmd('go --help')
    before, after = cli.out
    assert before.startswith('\x1b[1m\x1b[94mgo\x1b[0m: Leave')
    assert after.startswith('\x1b[3m\x1b[33mgo\x1b[0m: Leave')
    assert '\x1b[1mUsage:' in before and '\nUsage:' in after


@pytest.mark.parametrize('wrong', [{'title': 'red'}, {'command': 'bold rainbow'}])
def test_unknown_styles_and_colors_are_refused(styles, wrong):
    before = dict(STYLES)
    with pytest.raises(ValueError, match='title|rainbow'):
        set_colors(text='red', **wrong)
    assert STYLES == before


def test_style_names_in_text_stay_literal(cli):
    @command('go')
    def go(cli):
        '''Runs <command> with <value>'''

    cli.onecmd('go --help')
    assert 'Runs <command> with <value>' in cli.out[0]
