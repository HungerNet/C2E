from mapres import ascii_colors, setGlobalMaps

from .text import STYLES


def enable_default_colors():
    '''Color C2E's messages, using ANSI escape codes.'''
    setGlobalMaps(ascii_colors)


def set_colors(**styles):
    '''Choose the colors of C2E's messages, e.g. `set_colors(command='bold gold')`.

    heading: titles such as "Usage:"
    command: names of commands, subcommands and documented arguments
    option: names of params, flags and arguments
    value: types and default values
    text: descriptions
    error: the word "Error:"

    A style is one or more MapRes color names, or '' for plain text. Styles that
    are not given stay as they are. Colors only show once they are enabled.
    '''
    for name, style in styles.items():
        if name not in STYLES:
            raise ValueError(f'unknown style {name!r}, use one of: {", ".join(STYLES)}')
        for color in style.split():
            if color not in ascii_colors.__dataclass_fields__:
                raise ValueError(f'unknown color {color!r} for {name}')
    STYLES.update(styles)
