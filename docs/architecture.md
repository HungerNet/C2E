# Architecture

This page is for contributors. It describes how a typed line becomes a function call.

## Modules

```
c2e/
├── core.py       LiveCLI: reading lines, the async loop, output, on_error()
├── dsl.py        command, CommandSpec, ChildSpec, the COMMANDS registry, parse_line()
├── dispatch.py   dispatch() for console lines, dispatch_argv() for shell arguments
├── convert.py    text to bool, annotations and param types
├── inject.py     makes limit() and dry_run() available while a handler runs
├── help.py       help screens
├── text.py       paint(): styles, color tags, control characters
└── colors.py     enable_default_colors(), set_colors()
```

## From line to handler

```
console   run() ─► onecmd() ─► dispatch() ──► parse_line() ─► _run_line() ─┐
                                                                           ├─► _call() ─► handler
shell     run_argv() ───────► dispatch_argv() ─► argparse ─────────────────┘
```

1. `parse_line()` splits the line into command, positionals, params and flags. It knows
   nothing about the registered commands.
2. `_run_line()` checks and converts the input against the command's spec. A `UsageError` becomes a
   message; the handler does not run.
3. `_call()` injects the params and flags and calls the handler. Coroutines go to the
   console's event loop, or to a new one if there is none.

`dispatch_argv()` builds an `argparse` parser from the registry for every call. The two
paths share conversion, required params and `_call()`, so handlers cannot tell them apart.

## Reading lines

`read_line_raw()` runs in a worker thread. On Linux and macOS it puts the terminal in cbreak mode for
the time of one line, so handlers get a normal terminal and Ctrl-C still raises
`SIGINT`. It reads one byte at a time, which leaves the text after a line for the next
reader, and polls so that a cancelled `run()` does not leave a blocked thread behind.
Windows consoles are read with `msvcrt`.

## Injected names

Handlers read options by calling a global name of their module. `injected()` replaces that
global with a stand-in for the duration of the handler. The stand-in finds the value of the
current invocation through a `ContextVar`, so concurrent and nested commands do not see each
other's values, and passes everything else on to the original global. When the last handler
that uses the name returns, the original is restored.

## Colors

`paint()` resolves the tags of a template first and inserts values afterwards, so tags in user
text stay literal. Everything C2E prints about user input goes through it.

## Tests

```bash
pip install -e . pytest
pytest
```

| File | Covers |
| --- | --- |
| `tests/test_dispatch.py` | arguments, conversion, injection, help, colors |
| `tests/test_argv.py` | shell arguments |
| `tests/test_loop.py` | `run()` without a terminal, Windows keys |
| `tests/test_console.py` | the console in a real pseudo-terminal (not on Windows) |
| `tests/test_examples.py` | runs every program in `examples/` |
| `tests/test_docs.py` | links, code blocks, and that tutorials match `examples/` |

The "Complete program" of each tutorial is a copy of a file in `examples/`. Change both;
`test_docs.py` fails when they differ.

## Releases

A push to `main` or `dev` runs the tests and then publishes the version in `version.yaml`, unless a
tag with that version already exists or `run` is not `true`. Changes that should not be
released leave `version.yaml` alone.
