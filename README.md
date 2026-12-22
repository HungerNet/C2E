# C2E — Console Command Engine

C2E is a lightweight, async‑friendly console command framework for Python.  
It provides a terminal engine (`LiveCLI`) and a flexible command DSL for building interactive CLIs with subcommands, parameters, flags, and argument metadata.

C2E is extracted from the ServerWatcher CLI and generalized into a reusable standalone library.

---

## Features

- **Async console loop**  
  Uses `asyncio.to_thread` to keep the event loop responsive.

- **Direct terminal input**  
  Reads characters using `termios` in cbreak mode, with Backspace, Ctrl-U,
  Ctrl-C and Ctrl-D support. Set `echo = False` on your `LiveCLI` subclass if
  the attached console already echoes input.

- **Command DSL**  
  Decorators for commands, children, parameters, flags, and argument metadata.

- **Automatic help generation**  
  Built‑in help for commands, subcommands, and argument‑level usage.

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
  Only Python standard library + optional MapRes for color formatting.

---

## Installation

```bash
pip install c2e
```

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

Existing `LiveCLI.onecmd()` and interactive `parse_line()` behavior remains
available unchanged.
