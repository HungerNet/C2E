'''Styled output that keeps markup separate from the values shown in it.'''

import re
import unicodedata

from mapres import res
from mapres.exceptions import MapResError

_TAG = re.compile(r'<[A-Za-z][A-Za-z0-9_]*>')
_FIELD = re.compile(r'\{(\w+)\}')


def clean(value):
    '''Make control characters visible so text cannot drive the terminal.'''
    return ''.join(
        ch.encode('unicode_escape').decode()
        if unicodedata.category(ch) == 'Cc' and ch not in '\n\t'
        else ch
        for ch in str(value)
    )


def _has_colors():
    '''Whether color maps are registered. MapRes 3 raises for unknown tags.'''
    try:
        return res('<reset>') != '<reset>'
    except MapResError:
        return False


def paint(template, **values):
    '''Resolve the template's color tags, then fill in its {fields}.

    Values are inserted afterwards, so `<tags>` inside them stay literal.
    Without registered color maps the template's tags are dropped.
    '''
    styled = res(template) if _has_colors() else _TAG.sub('', template)
    return _FIELD.sub(lambda match: clean(values[match.group(1)]), styled)
