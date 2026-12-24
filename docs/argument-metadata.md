# Argument metadata

Some commands take an argument with a few well-known values, each with its own options.
Describe them by assigning a string to `__args__` in the handler:

```python
from c2e import command


@command('deploy')
def deploy(cli, target):
    '''Deploy the application'''
    __args__ = '''
    staging: [note], [--skip-tests]
    production: ticket, [note]
    '''
    cli.safePrint(f'Deploying to {target}, ticket {ticket()}')


@deploy.param('ticket')
def _ticket(value):
    '''The approved change ticket'''
    return value


@deploy.param('note')
def _note(value):
    '''A line for the deploy log'''
    return value


@deploy.flag('skip-tests')
def _skip_tests(value):
    '''Deploy without running the tests'''
    return value
```

## Format

One line per value of the **first argument**, followed by the options that belong to it:

```text
value: param, [param], --flag, [--flag]
value
```

| Written as | Meaning |
| --- | --- |
| `ticket` | a required param |
| `[note]` | an optional param |
| `[--skip-tests]` | a flag |
| `--skip-tests` | also just a flag: flags are never required |

Use the names users type, with hyphens. Params and flags still have to be registered with
`@deploy.param` and `@deploy.flag`.

## What it does

**Help.** `deploy --help` lists the values, and `help deploy production` (or
`deploy production --help`) shows only what belongs to `production`:

```text
production: Deploy the application
Usage: deploy production <ticket:str> [note:str]

    Params:
        ticket (type=str, default=None): The approved change ticket
        note (type=str, default=None): A line for the deploy log
```

### Required params

A required param without a value is reported and the handler does not run:

```text
Error: Missing required parameter ticket
```

A param with a default other than `None` is never missing. The check also applies to
[shell arguments](shell-arguments.md).

## What it does not do

- It does not restrict the argument. `deploy moon` still runs the handler; check the value
  yourself, for example with `if target not in deploy.args_meta`.
- It does not restrict options either. `deploy production --skip-tests` is accepted,
  because the command has that flag.
- A name that is listed but not registered is accepted at the console and ignored. Shell
  arguments refuse it.

## Without source code

C2E reads `__args__` from the handler's source, because a function's variables are not
visible from outside. Where the source is not available (`exec()`, frozen applications, the
interactive shell of some Python versions), the command still works but has no metadata.
Set it on the function instead:

```python
def deploy(cli, target):
    '''Deploy the application'''


deploy.__args__ = 'production: ticket, [note]'
deploy = command('deploy')(deploy)
```

`__args__` must be a plain string literal, not an f-string or a variable.
