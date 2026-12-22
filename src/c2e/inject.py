'''Expose parameter/flag accessors to a handler without damaging its module.

Handlers read their options by calling a module-level name, e.g. `count()`.
While a handler runs, that name is bound to a stand-in which looks the value up
per invocation, so concurrent and nested commands each see their own values.
When the last handler using the name returns, the original global is restored.
'''

import threading
from contextlib import contextmanager
from contextvars import ContextVar

_MISSING = object()
_LOCK = threading.RLock()
_CURRENT = ContextVar('c2e_accessors', default={})


class _StandIn:
    def __init__(self, name, original):
        self._name = name
        self._original = original
        self._active = []

    def __call__(self, *args, **kwargs):
        accessor = _CURRENT.get().get(self)
        if accessor is None:
            # Not called from a handler's context. Threads started by a handler
            # do not inherit the context, so fall back to the newest invocation
            # unless this is clearly a call to the original global.
            active = self._active[-1:]
            if active and not args and not kwargs:
                accessor = active[0]
            else:
                accessor = self._original
        if accessor is _MISSING:
            raise NameError(f'name {self._name!r} is not defined')
        return accessor(*args, **kwargs)

    def __getattr__(self, attr):
        # Other code in the module may still need the shadowed global.
        return getattr(self._original, attr)


@contextmanager
def injected(globals_, accessors):
    '''Bind each accessor name in globals_ for the duration of the block.'''
    stand_ins = {}
    with _LOCK:
        for name, accessor in accessors.items():
            current = globals_.get(name, _MISSING)
            if not isinstance(current, _StandIn):
                current = globals_[name] = _StandIn(name, current)
            current._active.append(accessor)
            stand_ins[current] = accessor

    token = _CURRENT.set({**_CURRENT.get(), **stand_ins})
    try:
        yield
    finally:
        _CURRENT.reset(token)
        with _LOCK:
            for stand_in, accessor in stand_ins.items():
                stand_in._active.remove(accessor)
                name = stand_in._name
                if stand_in._active or globals_.get(name) is not stand_in:
                    continue
                if stand_in._original is _MISSING:
                    del globals_[name]
                else:
                    globals_[name] = stand_in._original
