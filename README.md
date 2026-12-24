# C2E — Console Command Engine

C2E is a lightweight, async‑friendly console command framework for Python.  
It provides a terminal engine (`LiveCLI`) and a flexible command DSL for building interactive CLIs with subcommands, parameters, flags, and argument metadata.

C2E is extracted from the ServerWatcher CLI and generalized into a reusable standalone library.

---

## Features

- **Async console loop**  
  Uses `asyncio.to_thread` to keep the event loop responsive.

- **Direct terminal input**  
  Line editing with Backspace, Ctrl-U, Ctrl-C and Ctrl-D on Linux, macOS and
  Windows. Set `echo = False` on your `LiveCLI` subclass if
  the attached console already echoes input.

- **Command DSL**  
  Decorators for commands, children, parameters, flags, and argument metadata.

- **Automatic help generation**  
  Built‑in help for commands, subcommands, and argument‑level usage, through
  `help`, `help <command>` or `<command> --help`. `exit` closes the console.
  Define your own `help` or `exit` command to replace these.

- **Dynamic parameter/flag injection**  
  Handlers read parameter values and flag states by calling their names, e.g.
  `count()`. The names are bound only while the handler runs; copy a value to a
  local variable before using it in background work that outlives the handler.

- **Sync or async handlers**  
  `async def` commands run on the event loop that is running `LiveCLI.run()`.

- **Strict input**  
  Unknown flags and parameters, invalid values and extra arguments are reported
  instead of ignored.

- **Error isolation**  
  An exception in a command is shown and logged to the `c2e` logger, and the
  console keeps running. Override `LiveCLI.on_error()` to change this.

- **One-shot argv dispatch**
  `LiveCLI.run_argv()` maps the same command DSL to conventional shell arguments
  without changing the existing interactive parser.

- **View‑safe printing**  
  `safePrint()` integrates with external buffer systems without breaking terminal output.

- **Minimal dependencies**  
  Only the Python standard library and MapRes, which does the color formatting.

---

## Installation

```bash
pip install c2e
```

## Interactive Console

```python
import asyncio

from c2e import LiveCLI, command, enable_default_colors


@command('resize')
def resize(cli, path, scale: float = 1.0):
  '''Resize an image'''
  cli.safePrint(f'{path} x{scale}, quality {quality()}, dry run: {dry_run()}')


@resize.param('quality', type=int, default=80)
def _quality(value):
  '''Quality from 1 to 100'''
  return value


@resize.flag('dry-run')
def _dry_run(value):
  '''Only show what would happen'''
  return value


enable_default_colors()  # optional; without it messages are plain text
asyncio.run(LiveCLI().run())
```

```text
resize "my photo.png" 0.5 quality:90 --dry-run
```

- `name:value` sets a parameter and `--name` sets a flag. Hyphens in their names
  become underscores in Python.
- Use single or double quotes for text with spaces, or to pass something like
  `"host:8080"` or `"--text"` as a plain argument. URLs need no quotes.
- Arguments are converted to the handler's annotations. Booleans accept
  `true`/`false`, `yes`/`no`, `on`/`off` and `1`/`0`.

### Colors

The default colors are readable on dark and light terminals. Change any of them
with `set_colors()`, using one or more MapRes color names, or `''` for plain text:

```python
from c2e import enable_default_colors, set_colors

enable_default_colors()
set_colors(command='bold gold', text='gray')
```

| Style     | Used for                                               | Default        |
| --------- | ------------------------------------------------------ | -------------- |
| `heading` | Titles such as "Usage:"                                | `bold`         |
| `command` | Names of commands, subcommands and documented arguments | `bold blue`    |
| `option`  | Names of params, flags and arguments                   | `light_purple` |
| `value`   | Types and default values                               | plain          |
| `text`    | Descriptions                                           | plain          |
| `error`   | The word "Error:"                                      | `red`          |

## Process Arguments

Use `run_argv()` to dispatch a single command with normal positional arguments,
`--options`, and boolean flags:

```python
from c2e import LiveCLI, command


@command('greet')
def greet(cli, name: str):
  cli.safePrint(f'Hello, {name}!')


if __name__ == '__main__':
  LiveCLI().run_argv(prog='example')
```

`default_command` names the command to run when the arguments do not start with
one. To run a line of console syntax instead, use `LiveCLI.onecmd()`.

## Documentation

- **[Tutorials](https://github.com/HungerNet/C2E/blob/main/docs/tutorials/README.md)**: nine
  tutorials in two tracks, from a first command to a live server monitor
- **[Reference guides](https://github.com/HungerNet/C2E/blob/main/docs/README.md)**: one page
  per topic
- [Architecture](https://github.com/HungerNet/C2E/blob/main/docs/architecture.md) (contributors)
- Examples: [examples/](https://github.com/HungerNet/C2E/blob/main/examples/README.md)

## Development

```bash
pip install -e . pytest
pytest
```

## License

GPL-3.0, see [LICENSE](https://github.com/HungerNet/C2E/blob/main/LICENSE).
