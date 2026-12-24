# Console syntax

What users can type at the console, and in lines passed to `LiveCLI.onecmd()`. Shell
arguments follow the usual shell conventions instead, see [Shell arguments](shell-arguments.md).

```text
resize "my photo.png" 0.5 quality:90 --dry-run
└────┘ └────────────┘ └─┘ └────────┘ └───────┘
command   argument  argument  param     flag
```

The command comes first, and a subcommand right after it. Arguments, params and flags can
be mixed in any order after that; arguments keep their order among themselves.

| Typed | Read as |
| --- | --- |
| `word` | an argument |
| `name:value` | the param `name` |
| `name:` | the param `name` with empty text |
| `name:"two words"` | the param `name`, with spaces |
| `--name` | the flag `name` |
| `"anything"`, `'anything'` | an argument, exactly as written |

- Hyphens and underscores are the same in param and flag names: `--dry-run`, `--dry_run`.
- Param names ignore case. Command and flag names do not.
- Flags take no value: write `quality:90`, not `--quality=90` or `--quality 90`.
- A param that is given twice keeps the last value.

## Quotes

Quote text that has spaces, or that would be read as something else:

```text
say "good morning"
connect "localhost:8080"
say "--not-a-flag"
```

These need no quotes:

| Text | Why |
| --- | --- |
| `https://example.com` | `//` follows the colon |
| `C:\Users` | `\` follows the colon |
| `12:30` | a param name cannot start with a digit |
| `-5` | flags start with two hyphens |
| `don't` | quotes only count when they enclose the whole value |

There are no escape characters. To type one kind of quote, use the other around it:
`'say "hi"'`. A quote that is never closed is ordinary text.

## Built-in commands

| Command | Does |
| --- | --- |
| `help` | lists every command |
| `help <command>`, `<command> --help` | explains a command |
| `help <command> <subcommand>` | explains a subcommand |
| `help <command> <value>` | explains a value from the [argument metadata](argument-metadata.md) |
| `exit` | closes the console |

Define a command called `help` or `exit` to replace them.

## Keys

| Key | Does |
| --- | --- |
| Backspace | deletes a character |
| Ctrl-U | deletes the line |
| Ctrl-D | closes the console, on an empty line (Ctrl-Z on Windows) |
| Ctrl-C | interrupts the program |

Arrow keys are ignored: there is no history and the cursor stays at the end. Lines that
are typed or pasted while a command runs are kept and run afterwards.
