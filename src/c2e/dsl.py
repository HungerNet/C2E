import ast
from dataclasses import dataclass
import inspect
import re

# Re-exported: these used to be defined here.
from .help import help_arg, help_child, help_command  # noqa: F401

COMMANDS = {}

# ------------------------------------------------------------
# Shared metadata structures
# ------------------------------------------------------------

@dataclass
class ParamSpec:
    name: str
    type_: type
    default: object
    func: callable
    desc: str | None

@dataclass
class FlagSpec:
    name: str
    func: callable
    desc: str | None

@dataclass
class ArgMeta:
    name: str
    params: list[str]
    flags: list[str]
    required_params: set[str]
    required_flags: set[str]


# ------------------------------------------------------------
# Base class for CommandSpec and ChildSpec
# ------------------------------------------------------------

class BaseSpec:
    def __init__(self, func):
        self.func = func
        self.params = {}
        self.flags = {}
        self.args_meta = {}
        self.desc = self._doc(func)

        self._extract_args_block()
        self._parse_args_meta()
        self._infer_arg_requirement()

    def _doc(self, f):
        d = f.__doc__
        return d.strip().splitlines()[0].strip() if d else None

    def _extract_args_block(self):
        '''Read the string assigned to `__args__` in the function body.

        Function locals are only visible in the source. When that is missing
        (REPL, exec, frozen apps) commands still work, without this metadata;
        set `func.__args__` before registering the command to supply it.
        '''
        try:
            source = inspect.getsource(self.func)
        except (OSError, TypeError):
            return
        if source[:1].isspace():  # nested or in a class: give it a parent block
            source = 'if True:\n' + source
        try:
            tree = ast.parse(source)
        except SyntaxError:  # e.g. a lambda in the middle of an expression
            return

        function = next(
            (n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))),
            None,
        )
        for node in function.body if function else ():
            if (
                isinstance(node, ast.Assign)
                and any(isinstance(t, ast.Name) and t.id == '__args__' for t in node.targets)
                and isinstance(node.value, ast.Constant)
                and isinstance(node.value.value, str)
            ):
                self.func.__args__ = node.value.value

    def _parse_args_meta(self):
        raw = getattr(self.func, '__args__', None)
        if not raw:
            return

        for line in raw.splitlines():
            s = line.strip()
            if not s:
                continue

            if ':' in s:
                arg, rest = s.split(':', 1)
                arg = arg.strip()
                tokens = [t.strip() for t in rest.split(',') if t.strip()]
            else:
                arg = s
                tokens = []

            params = []
            flags = []
            req_p = set()
            req_f = set()

            for t in tokens:
                required = True
                if t.startswith('[') and t.endswith(']'):
                    required = False
                    t = t[1:-1].strip()

                if t.startswith('--'):
                    f = t[2:]
                    flags.append(f)
                    if required:
                        req_f.add(f)
                else:
                    params.append(t)
                    if required:
                        req_p.add(t)

            self.args_meta[arg] = ArgMeta(arg, params, flags, req_p, req_f)

    def _infer_arg_requirement(self):
        sig = inspect.signature(self.func)
        ps = list(sig.parameters.values())

        if len(ps) == 1:
            self.requires_arg = False
            self.optional_arg = False
        elif len(ps) == 2:
            p = ps[1]
            if p.default is inspect._empty:
                self.requires_arg = True
                self.optional_arg = False
            else:
                self.requires_arg = False
                self.optional_arg = True
        else:
            self.requires_arg = False
            self.optional_arg = False

    def param(self, name, type=str, default=None):
        def deco(f):
            py = name.replace('-', '_')
            d = f.__doc__.strip().splitlines()[0].strip() if f.__doc__ else None
            self.params[py] = ParamSpec(name, type, default, f, d)
            return f
        return deco

    def flag(self, name):
        def deco(f):
            py = name.replace('-', '_')
            d = f.__doc__.strip().splitlines()[0].strip() if f.__doc__ else None
            self.flags[py] = FlagSpec(name, f, d)
            return f
        return deco


class ChildSpec(BaseSpec):
    def __init__(self, parent, name, func):
        self.parent = parent
        self.name = name
        super().__init__(func)


class CommandSpec(BaseSpec):
    def __init__(self, name, func, namespace=False):
        self.name = name
        self.children = {}
        self.is_namespace = namespace
        super().__init__(func)

    def child(self, name):
        def deco(f):
            c = ChildSpec(self, name, f)
            self.children[name] = c
            # Expose it as an attribute too, unless that would hide our own
            # (a child may well be called "params" or "flags").
            if isinstance(getattr(self, name, c), ChildSpec):
                setattr(self, name, c)
            return c
        return deco


class CommandDSL:
    def __call__(self, name, namespace=False):
        def deco(f):
            spec = CommandSpec(name, f, namespace=namespace)
            COMMANDS[name] = spec
            return spec
        return deco

command = CommandDSL()


@dataclass
class ParsedArgs:
    sub: str | None
    pos: list[str]
    flags: dict[str, bool]
    params: dict[str, str]


# A token is a quoted string, optionally after "key:", or a run of non-spaces.
# Quotes only count when they enclose the whole value, so "don't" stays as it is.
_TOKEN = re.compile(
    r'''(?:(?P<key>[^\W\d][\w-]*):)?(?P<quote>["'])(?P<text>.*?)(?P=quote)(?=\s|$)'''
    r'''|(?P<plain>\S+)'''
)

# "key:value", where the key could be a parameter name and the value does not
# make it a URL (https://...) or a Windows path (C:\\...).
_PARAM = re.compile(r'([^\W\d][\w-]*):(?!//|\\)(.*)', re.DOTALL)


def parse_line(raw):
    '''Split a console line into command, positionals, flags and params.

    Quoted text is always taken literally: `"a b"` and `"--x"` are positionals.
    '''
    sub = None
    pos = []
    flags = {}
    params = {}

    for match in _TOKEN.finditer(raw):
        token = match['plain']
        if sub is None:
            sub = match['text'] if token is None else token
        elif token is None:
            if match['key']:
                params[match['key'].lower()] = match['text']
            else:
                pos.append(match['text'])
        elif token.startswith('--'):
            flags[token[2:]] = True
        elif param := _PARAM.fullmatch(token):
            params[param[1].lower()] = param[2]
        else:
            pos.append(token)

    return ParsedArgs(sub, pos, flags, params)
