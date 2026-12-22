'''Help screens for commands, subcommands and their arguments.'''

import inspect

from .text import paint

_NO_DESCRIPTION = 'No description'


def _type_name(type_):
    return getattr(type_, '__name__', str(type_))


def _optional(text):
    return paint('<dark_gray>[<reset>{text}<dark_gray>]<reset>', text=text)


def _required(text):
    return paint('<dark_gray><<reset>{text}<dark_gray>><reset>', text=text)


def _heading(title):
    return ['', paint('    <light_purple>{title}:<reset>', title=title)]


def _entry(name, desc):
    return paint(
        '        <green>{name}<reset>: <gray>{desc}<reset>',
        name=name,
        desc=desc or _NO_DESCRIPTION,
    )


def _params_section(params):
    if not params:
        return []
    return _heading('Params') + [
        paint(
            '        <blue>{name}<reset> (type=<gold>{type}<reset>, '
            'default=<gray>{default}<reset>): <gray>{desc}<reset>',
            name=param.name,
            type=_type_name(param.type_),
            default=param.default,
            desc=param.desc or _NO_DESCRIPTION,
        )
        for param in params
    ]


def _flags_section(flags):
    if not flags:
        return []
    return _heading('Flags') + [
        paint(
            '        <blue>--{name}<reset>: <gray>{desc}<reset>',
            name=flag.name,
            desc=flag.desc or _NO_DESCRIPTION,
        )
        for flag in flags
    ]


def _args_section(spec):
    if not spec.args_meta:
        return []
    lines = _heading('Args')
    for name, meta in spec.args_meta.items():
        parts = [paint('<green>{name}<reset>', name=name)]
        parts += [_optional(param) for param in meta.params]
        parts += [_optional(f'--{flag}') for flag in meta.flags]
        lines.append('        ' + ' '.join(parts))
    return lines


def _path(spec):
    '''The words that select a command, e.g. `server stop`.'''
    parent = getattr(spec, 'parent', None)
    if parent is None:
        return paint('<gold>{name}<reset>', name=spec.name)
    return paint(
        '<gold>{parent}<reset> <green>{name}<reset>', parent=parent.name, name=spec.name
    )


def _usage(*parts):
    return ' '.join([paint('<aqua>Usage:<reset>'), *parts])


def _spec_usage(spec):
    parts = [_path(spec)]
    arguments = list(inspect.signature(spec.func).parameters.values())[1:]
    for argument in arguments:
        if argument.kind is argument.VAR_POSITIONAL:
            parts.append(_optional(f'{argument.name}...'))
        elif argument.kind in (argument.POSITIONAL_ONLY, argument.POSITIONAL_OR_KEYWORD):
            name = argument.name if len(arguments) > 1 else 'arg'
            wrap = _required if argument.default is argument.empty else _optional
            parts.append(wrap(name))
    if spec.params:
        parts.append(_optional('params'))
    if spec.flags:
        parts.append(_optional('--flags'))
    return _usage(*parts)


def help_overview(commands):
    '''List every command.'''
    lines = [paint('<light_purple>Commands:<reset>')]
    lines += [_entry(cmd.name, cmd.desc) for cmd in commands.values()]
    if 'help' not in commands:
        lines.append(_entry('help', 'Show this list, or "help <command>" for details'))
    if 'exit' not in commands:
        lines.append(_entry('exit', 'Close the console'))
    return '\n'.join(lines)


def help_command(cmd):
    lines = [
        paint(
            '<bold><yellow>{name}<reset>: <gray>{desc}<reset>',
            name=cmd.name,
            desc=cmd.desc or _NO_DESCRIPTION,
        )
    ]
    if cmd.children:
        lines.append(_usage(_path(cmd), _required('child')))
        lines += _heading('Children')
        lines += [_entry(child.name, child.desc) for child in cmd.children.values()]
        return '\n'.join(lines)

    lines.append(_spec_usage(cmd))
    lines += _args_section(cmd)
    lines += _params_section(cmd.params.values())
    lines += _flags_section(cmd.flags.values())
    return '\n'.join(lines)


def help_child(child):
    lines = [
        paint(
            '<bold><green>{name}<reset>: <gray>{desc}<reset>',
            name=child.name,
            desc=child.desc or _NO_DESCRIPTION,
        ),
        _spec_usage(child),
    ]
    lines += _args_section(child)
    lines += _params_section(child.params.values())
    lines += _flags_section(child.flags.values())
    return '\n'.join(lines)


def help_arg(spec, meta):
    '''Help for one documented argument of a command or subcommand.'''
    params = {name: spec.params.get(name.replace('-', '_')) for name in meta.params}
    flags = {name: spec.flags.get(name.replace('-', '_')) for name in meta.flags}

    usage = [_path(spec), paint('<aqua>{name}<reset>', name=meta.name)]
    for wrap, required in ((_required, True), (_optional, False)):
        for name, param in params.items():
            if (name in meta.required_params) is required:
                usage.append(wrap(f'{name}:{_type_name(param.type_) if param else "str"}'))
    if flags:
        usage.append(_optional('--flags'))

    lines = [
        paint(
            '<bold><aqua>{name}<reset>: <gray>{desc}<reset>',
            name=meta.name,
            desc=spec.desc or _NO_DESCRIPTION,
        ),
        _usage(*usage),
    ]
    lines += _params_section([param for param in params.values() if param])
    lines += _flags_section([flag for flag in flags.values() if flag])
    return '\n'.join(lines)
