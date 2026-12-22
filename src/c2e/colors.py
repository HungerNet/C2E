from mapres import ascii_colors, setGlobalMaps


def enable_default_colors():
    '''Color C2E's messages, using ANSI escape codes.'''
    setGlobalMaps(ascii_colors)
