# C2E documentation

## Tutorials

Start here if you are new: [tutorials/](tutorials/README.md), nine tutorials in two tracks.

| Track | Tutorials |
| --- | --- |
| 1. The basics | [01 First console](tutorials/basics/01-first-console.md) · [02 Params and flags](tutorials/basics/02-params-and-flags.md) · [03 Subcommands](tutorials/basics/03-subcommands.md) · [04 Help and metadata](tutorials/basics/04-help-and-metadata.md) · [05 Shell commands](tutorials/basics/05-shell-commands.md) |
| 2. Building applications | [06 Your own console](tutorials/applications/06-custom-console.md) · [07 Background jobs](tutorials/applications/07-background-jobs.md) · [08 Testing](tutorials/applications/08-testing.md) · [09 Capstone: server watcher](tutorials/applications/09-server-watcher.md) |

## Reference guides

1. [Getting started](getting-started.md): install, a first program, the pieces of C2E
2. [Commands](commands.md): registering commands, arguments, conversion, subcommands, return values
3. [Params and flags](params-and-flags.md): options, reading them, transforming and validating them
4. [Argument metadata](argument-metadata.md): `__args__`, documented arguments and required params
5. [Console syntax](console-syntax.md): what users can type, quoting, keys, built-in commands
6. [The console](console.md): `LiveCLI`, prompts, output, error handling, stopping
7. [Shell arguments](shell-arguments.md): `run_argv()`, exit codes, differences from the console
8. [Async](async.md): `async def` commands, threads and background work
9. [Help and colors](help-and-colors.md): help screens, `enable_default_colors()`, `set_colors()`
10. [Errors](errors.md): every message and what to do about it
11. [Architecture](architecture.md): for contributors, including the test suite

Runnable examples: [examples/](../examples/README.md).
