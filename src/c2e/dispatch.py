import argparse
import asyncio
import inspect
import sys

from mapres import res
from .dsl import COMMANDS, parse_line, help_command, help_child, help_arg
from .inject import injected


def help_cmd_arg(cmd, meta):
    lines = []
    a = meta.name
    lines.append(res(f'<bold><aqua>{a}<reset>: <gray>Retrieve and print the {a} of the server<reset>'))

    u = res(f'<aqua>Usage:<reset> <gold>{cmd.name}<reset> <aqua>{a}<reset>')
    req = []
    opt = []

    for pn in meta.params:
        ps = cmd.params.get(pn.replace('-', '_'))
        t = ps.type_.__name__ if ps else 'str'
        if pn in meta.required_params:
            req.append(res(f'<dark_gray>\\<<reset>{pn}:{t}<dark_gray>\\><reset>'))
        else:
            opt.append(res(f'<dark_gray>[<reset>{pn}:{t}<dark_gray>]<reset>'))

    if req:
        u += ' ' + ' '.join(req)
    if opt:
        u += ' ' + ' '.join(opt)
    if meta.flags:
        u += res(' <dark_gray>[<reset>--flags<dark_gray>]<reset>')
    lines.append(u)

    if meta.params:
        lines.append('')
        lines.append(res('\0    <light_purple>Params:<reset>'))
        for pn in meta.params:
            ps = cmd.params.get(pn.replace('-', '_'))
            if not ps:
                continue
            t = ps.type_.__name__
            d = ps.desc or 'No description'
            lines.append(
                res(f'\0        <blue>{pn}<reset> (type=<gold>{t}<reset>, default=<gray>{ps.default}<reset>): <gray>{d}<reset>')
            )

    if meta.flags:
        lines.append('')
        lines.append(res('\0    <light_purple>Flags:<reset>'))
        for fn in meta.flags:
            fs = cmd.flags.get(fn.replace('-', '_'))
            if not fs:
                continue
            d = fs.desc or 'No description'
            lines.append(res(f'\0        <blue>--{fn}<reset>: <gray>{d}<reset>'))

    return '\n'.join(lines)


class UsageError(Exception):
    """The user's input does not match the command's definition."""


def _error(cli, text):
    # `text` can contain user input, so it must never be parsed as markup.
    return cli.safePrint(res('<red>Error:<reset> <gray>') + text + res('<reset>'))


def _positional_parameters(func):
    """Positional parameters of a handler, excluding the leading `cli`."""
    return [
        parameter
        for parameter in list(inspect.signature(func).parameters.values())[1:]
        if parameter.kind in (
            inspect.Parameter.POSITIONAL_ONLY,
            inspect.Parameter.POSITIONAL_OR_KEYWORD,
        )
    ]


def _check_positionals(spec, kind, values):
    parameters = _positional_parameters(spec.func)
    required = [p for p in parameters if p.default is inspect.Parameter.empty]
    if len(values) < len(required):
        if len(parameters) == 1:
            raise UsageError(f'{kind} {spec.name} requires an argument')
        raise UsageError(f'Missing argument {required[len(values)].name}')

    variadic = any(
        p.kind is inspect.Parameter.VAR_POSITIONAL
        for p in inspect.signature(spec.func).parameters.values()
    )
    if len(values) > len(parameters) and not variadic:
        raise UsageError(f'Unexpected argument {values[len(parameters)]}')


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
            raise UsageError(f'Unknown parameter {name}')
        type_ = spec.params[key].type_
        try:
            values[key] = type_(raw)
        except Exception:
            expected = getattr(type_, '__name__', str(type_))
            raise UsageError(f'Invalid value {raw!r} for {name} (expected {expected})') from None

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


def _run_line(cli, spec, kind, positionals, parsed):
    try:
        _check_positionals(spec, kind, positionals)
        arg = positionals[0] if positionals else None
        values, present = _match_options(spec, arg, parsed.params, parsed.flags)
    except UsageError as exc:
        return _error(cli, str(exc))

    accessors = {}
    for key, param in spec.params.items():
        accessors[key] = lambda func=param.func, value=values[key]: func(value)
    for key in spec.flags:
        accessors[key] = lambda value=key in present: value
    return _call(cli, spec, positionals, accessors)


def dispatch(cli, line):
    p = parse_line(line)
    if not p.sub:
        return

    cmd = COMMANDS.get(p.sub)
    if not cmd:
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
        return cli.safePrint(help_cmd_arg(cmd, meta))

    return _run_line(cli, cmd, 'Command', p.pos, p)


def dispatch_argv(cli, argv=None, *, prog='c2e', description=None, default_command=None):
    """Dispatch process-style argv while leaving the interactive parser unchanged."""
    arguments = list(sys.argv[1:] if argv is None else argv)
    if (
        default_command
        and arguments
        and arguments[0] not in COMMANDS
        and arguments[0] not in {'-h', '--help'}
    ):
        arguments.insert(0, default_command)

    parser = argparse.ArgumentParser(prog=prog, description=description)
    subparsers = parser.add_subparsers(dest='_c2e_command', required=True)

    def add_options(command_parser, spec):
        for parameter in _positional_parameters(spec.func):
            annotation = parameter.annotation
            # `Parameter.empty` is itself a class, so rule it out explicitly.
            if annotation is inspect.Parameter.empty or not isinstance(annotation, type):
                argument_type = str
            else:
                argument_type = annotation
            options = {'type': argument_type}
            if parameter.default is not inspect.Parameter.empty:
                options['nargs'] = '?'
                options['default'] = parameter.default
            command_parser.add_argument(parameter.name, **options)

        for name, param in spec.params.items():
            command_parser.add_argument(
                f'--{param.name}',
                dest=name,
                type=param.type_,
                default=param.default,
                help=param.desc,
            )

        for name, flag in spec.flags.items():
            command_parser.add_argument(
                f'--{flag.name}',
                dest=name,
                action='store_true',
                help=flag.desc,
            )

        command_parser.set_defaults(_c2e_spec=spec)

    for spec in COMMANDS.values():
        command_parser = subparsers.add_parser(spec.name, help=spec.desc)
        if spec.children:
            children = command_parser.add_subparsers(dest='_c2e_child', required=True)
            for child in spec.children.values():
                child_parser = children.add_parser(child.name, help=child.desc)
                add_options(child_parser, child)
        else:
            add_options(command_parser, spec)

    parsed = parser.parse_args(arguments)
    spec = parsed._c2e_spec
    positionals = [
        getattr(parsed, parameter.name)
        for parameter in _positional_parameters(spec.func)
    ]

    try:
        _check_required_params(
            spec,
            positionals[0] if positionals else None,
            {key: getattr(parsed, key) for key in spec.params},
        )
    except UsageError as exc:
        parser.error(str(exc))

    accessors = {}
    for key, option in {**spec.params, **spec.flags}.items():
        accessors[key] = lambda func=option.func, value=getattr(parsed, key): func(value)
    return _call(cli, spec, positionals, accessors)
