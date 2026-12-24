# C2E tutorials

Nine tutorials in two tracks. Each one builds a small, complete program and then explains
the part of C2E that makes it work. Work through them in order: every tutorial uses what
the previous ones introduced. The [reference guides](../README.md) list every option; the
tutorials teach how the pieces fit together.

```
Track 1: the basics             Track 2: building applications

01 First console                06 Your own console
02 Params and flags             07 Background jobs
03 Subcommands          ──►     08 Testing
04 Help and metadata            09 Capstone: server watcher
05 Shell commands
```

## Track 1: the basics

| # | Tutorial | You build | You learn |
| --- | --- | --- | --- |
| 01 | [First console](basics/01-first-console.md) | a console with two commands | `@command`, `LiveCLI`, arguments, conversion |
| 02 | [Params and flags](basics/02-params-and-flags.md) | a "largest files" finder | `.param()`, `.flag()`, transforming and validating values, quoting |
| 03 | [Subcommands](basics/03-subcommands.md) | a to-do list | `.child()`, sharing state through `cli` |
| 04 | [Help and metadata](basics/04-help-and-metadata.md) | a deploy command | help screens, `__args__`, required params, `set_colors()` |
| 05 | [Shell commands](basics/05-shell-commands.md) | a checksum tool for the shell and the console | `run_argv()`, exit codes |

## Track 2: building applications

| # | Tutorial | You build | You learn |
| --- | --- | --- | --- |
| 06 | [Your own console](applications/06-custom-console.md) | a bank with a prompt and friendly errors | subclassing `LiveCLI`, `on_error()`, logging |
| 07 | [Background jobs](applications/07-background-jobs.md) | repeating reminders | `async def` handlers, tasks, where handlers run |
| 08 | [Testing](applications/08-testing.md) | a pytest suite for commands | `onecmd()`, scripted sessions |
| 09 | [Capstone: server watcher](applications/09-server-watcher.md) | a live server monitor that also runs from cron | everything together |

## Conventions used in the tutorials

- You need Python 3.10 or newer and `pip install c2e`.
- Every complete program is also a file in [examples/](../../examples/README.md), where the
  test suite runs it.
- In the transcripts, lines that start with `>` are what you type. C2E does not print a
  prompt itself; [06](applications/06-custom-console.md) adds one. The empty line that C2E prints
  after each command is left out.
