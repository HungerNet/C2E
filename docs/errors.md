# Errors

## Messages users see

At the console these start with `Error:`, and the handler does not run.

| Message | Cause |
| --- | --- |
| `Unknown command X` | no command has that name; names are case-sensitive |
| `Missing subcommand` | a [group](commands.md#subcommands) was typed without a subcommand |
| `Unknown subcommand X` | the group has no such subcommand |
| `Command X requires an argument`, `Subcommand X requires an argument` | the handler takes one argument and none was given |
| `Missing argument X` | the handler takes several arguments and `X` was not given |
| `Unexpected argument X` | more arguments than the handler takes; text with spaces needs [quotes](console-syntax.md#quotes) |
| `Invalid value 'X' for Y (expected Z)` | the value could not be [converted](commands.md#conversion) |
| `Unknown flag --X` | the command has no such flag, or a value was added with `=` |
| `Unknown parameter X (to pass it as an argument, quote it: "X:Y")` | the text looks like a param; quote it if it is not |
| `Missing required parameter X` | the [argument metadata](argument-metadata.md#required-params) requires it |
| `Unknown argument X` | `--help` for a value that is not in the metadata |
| `SomeError: ...` | the handler raised an exception, see [Errors in commands](console.md#errors-in-commands) |

With [shell arguments](shell-arguments.md), `argparse` reports wrong input in its own words
and exits with code 2.

Control characters in these messages are shown as text such as `\x1b`, so input cannot
send commands to the terminal.

## Common problems

**The console closes after a command.** The handler
[returns a true value](commands.md#return-values).

**`NameError: name 'limit' is not defined`.** A param or flag was read after its handler
returned, in another module, or in a command that does not register it. See
[Read them](params-and-flags.md#read-them).

**`limit()` returns `None`.** The function under `@command.param` does not `return` its
value.

**`'CommandSpec' object is not callable`.** `@command` replaces the function. Move the shared
code into a normal function, see [Register a command](commands.md#register-a-command).

**`Unknown command`, although the code has it.** The module that defines the command was
never imported.

**A traceback appears below an error.** Python prints it because logging is not set up, see
[Errors in commands](console.md#errors-in-commands).

**`RuntimeError: no running event loop` from `asyncio.create_task()`.** The handler is a
regular function. Make it `async def`, see [Where handlers run](async.md#where-handlers-run).

**Help shows no colors.** Call `enable_default_colors()` first.
