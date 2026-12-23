'''Styled output that keeps markup separate from the values shown in it.'''

import re
import unicodedata

from mapres import res
from mapres.exceptions import MapResError

_TAG = re.compile(r'<[A-Za-z][A-Za-z0-9_]*>')
_FIELD = re.compile(r'\{(\w+)\}')

# What each part of a message looks like; set_colors() changes it. Plain text, blue,
# light_purple and red are the only choices readable on both dark and light terminals.
STYLES = {
    'heading': 'bold',
    'command': 'bold blue',
    'option': 'light_purple',
    'value': '',
    'text': '',
    'error': 'red',
}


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


def _expand(match):
    '''Turn a style's tag, such as <command>, into its color tags.'''
    style = STYLES.get(match.group()[1:-1])
    if style is None:
        return match.group()
    return ''.join(f'<{color}>' for color in style.split())


def paint(template, **values):
    '''Resolve the template's style and color tags, then fill in its {fields}.

    Values are inserted afterwards, so `<tags>` inside them stay literal.
    Without registered color maps the template's tags are dropped.
    '''
    template = _TAG.sub(_expand, template)
    styled = res(template) if _has_colors() else _TAG.sub('', template)
    return _FIELD.sub(lambda match: clean(values[match.group(1)]), styled)
