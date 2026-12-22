'''Turn typed text into the types that handlers and params declare.'''

import inspect
import types
import typing

_TRUE = {'1', 'true', 'yes', 'y', 'on'}
_FALSE = {'0', 'false', 'no', 'n', 'off'}

# Annotations that one word of text cannot be converted to in a useful way.
_AS_TEXT = {inspect.Parameter.empty, str, object, typing.Any, bytes, list, tuple, set, frozenset, dict}


def parse_bool(raw):
    '''Convert text to a bool; plain bool('false') would be True.'''
    if isinstance(raw, bool):
        return raw
    word = str(raw).strip().lower()
    if word in _TRUE:
        return True
    if word in _FALSE:
        return False
    raise ValueError(f'not a boolean: {raw!r}')


parse_bool.__name__ = 'bool'  # argparse shows this in its error messages


def param_converter(type_):
    '''Return the converter for a param's `type`, which may be any callable.'''
    return parse_bool if type_ is bool else type_


def annotation_converter(type_):
    '''Return the converter for a handler argument's annotation.'''
    if typing.get_origin(type_) in (typing.Union, types.UnionType):
        options = [t for t in typing.get_args(type_) if t is not type(None)]
        type_ = options[0] if len(options) == 1 else str  # Optional[X] acts as X
    if type_ is bool:
        return parse_bool
    if typing.get_origin(type_) is not None or not callable(type_):
        return str
    return str if type_ in _AS_TEXT else type_
