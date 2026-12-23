import argparse
import asyncio
import inspect
import sys

from .convert import annotation_converter, param_converter
from .dsl import COMMANDS, parse_line
from .help import help_arg, help_child, help_command, help_overview
from .inject import injected
from .text import paint


class UsageError(Exception):
    """The user's input does not match the command's definition."""


def _error(cli, text):
    return cli.safePrint(paint('<error>Error:<reset> <text>{text}<reset>', text=text))


def _signature(func):
    try:
        # Also resolves annotations written as strings.
        return inspect.signature(func, eval_str=True)
    except Exception:
        return inspect.signature(func)


def _positional_parameters(func):
    """Return a handler's positionals after `cli`, and its `*args` if any."""
    parameters = list(_signature(func).parameters.values())
    variadic = next((p for p in parameters if p.kind is p.VAR_POSITIONAL), None)
    positional = [
        p for p in parameters[1:]
        if p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD)
    ]
    return positional, variadic


def _convert(convert, raw, name):
    try:
        return convert(raw)
    except Exception:
        expected = getattr(convert, '__name__', str(convert))
        raise UsageError(f'Invalid value {raw!r} for {name} (expected {expected})') from None


def _bind_positionals(spec, kind, raw):
    """Check the number of positionals and convert them to their annotations."""
    parameters, variadic = _positional_parameters(spec.func)
    required = [p for p in parameters if p.default is p.empty]
    if len(raw) < len(required):
        if len(parameters) == 1:
            raise UsageError(f'{kind} {spec.name} requires an argument')
        raise UsageError(f'Missing argument {required[len(raw)].name}')
    if len(raw) > len(parameters) and not variadic:
        raise UsageError(f'Unexpected argument {raw[len(parameters)]}')

    parameters += [variadic] * (len(raw) - len(parameters))
    return [
        _convert(annotation_converter(p.annotation), value, p.name)
        for p, value in zip(parameters, raw)
    ]


def _flag_value(func, present):
    """Let a flag's function transform its state.

    Functions that only declare the flag, by taking no argument or returning
    nothing, leave the plain boolean.
    """
    if not inspect.signature(func).parameters:
        return present
    value = func(present)
    return present if value is None else value


def _accessors(spec, values, present):
    accessors = {}
    for key, param in spec.params.items():
        accessors[key] = lambda func=param.func, value=values[key]: func(value)
    for key, flag in spec.flags.items():
        accessors[key] = lambda func=flag.func, on=key in present: _flag_value(func, on)
    return accessors


def _check_required_params(spec, arg, values):
    """Enforce the params that `__args__` marks as required for `arg`."""
    meta = spec.args_meta.get(str(arg))  # run_argv may have converted it
    if not meta:
        return
    for name in meta.params:
        key = name.replace('-', '_')
        if name in meta.required_params and key in spec.params and values[key] is None:
            raise UsageError(f'Missing required parameter {name}')


def _match_options(spec, arg, params, flags):
    """Match typed params and flags to the spec, rejecting anything unknown."""
    meta = spec.args_meta.get(arg)

    # Names documented in `__args__` but never registered stay accepted.
    known_flags = set(spec.flags)
    known_params = {key.lower(): key for key in spec.params}
    documented_params = set()
    if meta:
        known_flags.update(f.replace('-', '_') for f in meta.flags)
        documented_params.update(p.replace('-', '_').lower() for p in meta.params)

    present = set()
    for name in flags:
        key = name.replace('-', '_')
        if key not in known_flags:
            raise UsageError(f'Unknown flag --{name}')
        present.add(key)

    values = {key: param.default for key, param in spec.params.items()}
    for name, raw in params.items():
        normalized = name.replace('-', '_').lower()
        key = known_params.get(normalized)
        if key is None:
            if normalized in documented_params:
                continue
            raise UsageError(
                f'Unknown parameter {name} (to pass it as an argument, quote it: "{name}:{raw}")'
            )
        values[key] = _convert(param_converter(spec.params[key].type_), raw, name)

    _check_required_params(spec, arg, values)
    return values, present


def _call(cli, spec, positionals, accessors):
    """Run a handler, resolving `async def` handlers to their result.

    From synchronous code (or LiveCLI's worker thread) this returns the final
    result. When called on a running event loop it cannot block, so an async
    handler yields an awaitable instead.
    """
    globals_ = spec.func.__globals__
    with injected(globals_, accessors):
        result = spec.func(cli, *positionals)
    if not inspect.isawaitable(result):
        return result

    async def finish():
        with injected(globals_, accessors):
            return await result

    try:
        asyncio.get_running_loop()
    except RuntimeError:
        pass
    else:
        return finish()

    # LiveCLI.run() dispatches from a worker thread; keep async handlers on the
    # application's own loop so they can use its tasks, locks and connections.
    loop = getattr(cli, '_c2e_loop', None)
    if loop is not None and loop.is_running():
        return asyncio.run_coroutine_threadsafe(finish(), loop).result()
    return asyncio.run(finish())


def _run_line(cli, spec, kind, raw, parsed):
    try:
        positionals = _bind_positionals(spec, kind, raw)
        values, present = _match_options(
            spec, raw[0] if raw else None, parsed.params, parsed.flags
        )
    except UsageError as exc:
        return _error(cli, str(exc))
    return _call(cli, spec, positionals, _accessors(spec, values, present))


def _builtin(cli, p):
    """Handle `help` and `exit`, unless the application defines its own."""
    if p.sub == 'exit' and 'help' not in p.flags:
        return True
    if p.sub == 'help' and p.pos and p.pos[0] not in ('help', 'exit'):
        return dispatch(cli, ' '.join([*p.pos, '--help']))
    return cli.safePrint(help_overview(COMMANDS))


def dispatch(cli, line):
    p = parse_line(line)
    if not p.sub:
        return

    cmd = COMMANDS.get(p.sub)
    if not cmd:
        if p.sub in ('help', 'exit'):
            return _builtin(cli, p)
        return _error(cli, f'Unknown command {p.sub}')

    # top-level help (no args)
    if 'help' in p.flags and not p.pos:
        return cli.safePrint(help_command(cmd))

    if cmd.children:
        if not p.pos:
            return _error(cli, 'Missing subcommand')

        cname = p.pos[0]
        child = cmd.children.get(cname)
        if not child:
            return _error(cli, f'Unknown subcommand {cname}')

        if 'help' in p.flags:
            if len(p.pos) == 1:
                return cli.safePrint(help_child(child))
            meta = child.args_meta.get(p.pos[1])
            if not meta:
                return _error(cli, f'Unknown argument {p.pos[1]}')
            return cli.safePrint(help_arg(child, meta))

        return _run_line(cli, child, 'Subcommand', p.pos[1:], p)

    if 'help' in p.flags:
        meta = cmd.args_meta.get(p.pos[0])
        if not meta:
            return _error(cli, f'Unknown argument {p.pos[0]}')
        return cli.safePrint(help_arg(cmd, meta))

    return _run_line(cli, cmd, 'Command', p.pos, p)


def dispatch_argv(cli, argv=None, *, prog='c2e', description=None, default_command=None):
    """Dispatch process-style argv while leaving the interactive parser unchanged."""
    arguments = list(sys.argv[1:] if argv is None else argv)
    if default_command and (
        not arguments
        or arguments[0] not in COMMANDS and arguments[0] not in {'-h', '--help'}
    ):
        arguments.insert(0, default_command)

    parser = argparse.ArgumentParser(prog=prog, description=description)
    subparsers = parser.add_subparsers(dest='_c2e_command', required=True)

    def describe(text):
        return text and text.replace('%', '%%')  # argparse expands "%"

    # The dest prefixes keep a positional, a param and a flag with the same
    # name from overwriting each other.
    def add_options(command_parser, spec):
        positional, variadic = _positional_parameters(spec.func)
        for parameter in positional:
            options = {'type': annotation_converter(parameter.annotation), 'metavar': parameter.name}
            if parameter.default is not parameter.empty:
                options['nargs'] = '?'
                options['default'] = parameter.default
            command_parser.add_argument(f'arg:{parameter.name}', **options)
        if variadic:
            command_parser.add_argument(
                'rest:',
                nargs='*',
                type=annotation_converter(variadic.annotation),
                metavar=variadic.name,
            )

        for key, param in spec.params.items():
            command_parser.add_argument(
                f'--{param.name}',
                dest=f'param:{key}',
                metavar=key.upper(),
                type=param_converter(param.type_),
                default=param.default,
                help=describe(param.desc),
            )

        for key, flag in spec.flags.items():
            command_parser.add_argument(
                f'--{flag.name}',
                dest=f'flag:{key}',
                action='store_true',
                help=describe(flag.desc),
            )

        command_parser.set_defaults(_c2e_spec=spec)

    for spec in COMMANDS.values():
        command_parser = subparsers.add_parser(spec.name, help=describe(spec.desc))
        if spec.children:
            children = command_parser.add_subparsers(dest='_c2e_child', required=True)
            for child in spec.children.values():
                child_parser = children.add_parser(child.name, help=describe(child.desc))
                add_options(child_parser, child)
        else:
            add_options(command_parser, spec)

    parsed = parser.parse_args(arguments)
    spec = parsed._c2e_spec
    positionals = [
        getattr(parsed, f'arg:{parameter.name}')
        for parameter in _positional_parameters(spec.func)[0]
    ]
    positionals += getattr(parsed, 'rest:', None) or []
    values = {key: getattr(parsed, f'param:{key}') for key in spec.params}
    present = {key for key in spec.flags if getattr(parsed, f'flag:{key}')}

    try:
        _check_required_params(spec, positionals[0] if positionals else None, values)
    except UsageError as exc:
        parser.error(str(exc))
    return _call(cli, spec, positionals, _accessors(spec, values, present))
