# Help and colors

## Help

Help screens are made from what you register: names, docstrings, annotations and defaults.

| Typed | Shows |
| --- | --- |
| `help` | every command with its description |
| `help export`, `export --help` | usage, documented values, params and flags |
| `help user`, `user --help` | the subcommands of a group |
| `help user add`, `user add --help` | a subcommand |
| `help deploy production` | one value from the [argument metadata](argument-metadata.md) |

```text
export: Export a table
Usage: export <arg> [params] [--flags]

    Params:
        limit (type=int, default=100): Maximum number of rows

    Flags:
        --dry-run: Only show what would happen
```

- Descriptions are the **first line** of a docstring: the handler's for a command, the
  decorated function's for a param or flag.
- `<...>` is required and `[...]` is optional.
- A single argument is shown as `arg`. With several, each is shown by its name.

Define a command called `help` to replace the overview. `<command> --help` keeps working.

## Colors

Messages are plain text until you turn colors on:

```python
from c2e import enable_default_colors

enable_default_colors()
```

This registers MapRes' ANSI color map for the whole process. C2E does not check where its
output goes, so skip the call when that is not a terminal:

```python
import sys

if sys.stdout.isatty():
    enable_default_colors()
```

The default colors are readable on dark and light terminals. Change any of them with one
or more color names, or `''` for plain text:

```python
from c2e import set_colors

set_colors(command='bold gold', text='gray')
```

| Style | Used for | Default |
| --- | --- | --- |
| `heading` | titles such as "Usage:" | `bold` |
| `command` | names of commands, subcommands and documented arguments | `bold blue` |
| `option` | names of params, flags and arguments | `light_purple` |
| `value` | types and default values | plain |
| `text` | descriptions | plain |
| `error` | the word "Error:" | `red` |

Color names: `black`, `dark_blue`, `dark_green`, `dark_aqua`, `dark_red`, `dark_purple`, `gold`,
`gray`, `dark_gray`, `blue`, `green`, `aqua`, `red`, `light_purple`, `yellow`, `white`, and the
modifiers `bold` and `italic`.

Unknown styles and colors raise a `ValueError`, and then none of the styles change.

## Colors in your own output

`safePrint()` prints text as it is, without looking for color tags. Use MapRes to color it:

```python
from mapres import res

cli.safePrint(res('<green>Done<reset>'))
```

Color tags only work once colors are enabled. Without them MapRes 2 prints the tags and
MapRes 3 raises an error.
