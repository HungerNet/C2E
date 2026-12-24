# 04 · Help and metadata

This builds on [03](03-subcommands.md): you can organize commands.

## What you will build

A `deploy` command with two targets. Production needs a ticket, staging does not, and
`help` knows the difference. It only prints, so you can try it safely.

```text
> deploy staging --skip-tests note:"try it"
Deploying to staging
  note:   try it
  tests:  skipped
> deploy production
Error: Missing required parameter ticket
```

## Step 1: look at the help you already have

You have been writing help since tutorial 01. Descriptions come from the first line of each
docstring; types and defaults come from the code:

```text
> help deploy
deploy: Deploy the application
Usage: deploy <arg> [params] [--flags]
...
```

`<arg>` is required, `[params]` is optional.

## Step 2: describe the targets

The usage says `<arg>`, but which values are there? Assign a string to `__args__` inside the
handler:

```python
@command('deploy')
def deploy(cli, target):
    '''Deploy the application'''
    __args__ = '''
    staging: [note], [--skip-tests]
    production: ticket, [note]
    '''
```

Each line is a value of the first argument, followed by the params and flags that belong to
it. Brackets mean optional. `ticket` has none, so C2E requires it for production.

## Step 3: ask for help on one value

```text
> help deploy production
production: Deploy the application
Usage: deploy production <ticket:str> [note:str]

    Params:
        ticket (type=str, default=None): The approved change ticket
        note (type=str, default=None): A line for the deploy log
```

## Step 4: check what metadata does not

`__args__` documents the values; it does not limit them. `deploy moon` still reaches your
handler. The parsed metadata is available as `deploy.args_meta`, which makes the check short:

```python
if target not in deploy.args_meta:
    cli.safePrint(f'Unknown target {target}, use one of: {", ".join(deploy.args_meta)}')
```

## Complete program

```python
import asyncio

from c2e import LiveCLI, command, enable_default_colors, set_colors


@command('deploy')
def deploy(cli, target):
    '''Deploy the application'''
    __args__ = '''
    staging: [note], [--skip-tests]
    production: ticket, [note]
    '''
    if target not in deploy.args_meta:
        cli.safePrint(f'Unknown target {target}, use one of: {", ".join(deploy.args_meta)}')
        return
    if target == 'production' and skip_tests():
        cli.safePrint('Tests cannot be skipped for production')
        return

    cli.safePrint(f'Deploying to {target}')
    if ticket():
        cli.safePrint(f'  ticket: {ticket()}')
    if note():
        cli.safePrint(f'  note:   {note()}')
    cli.safePrint(f'  tests:  {"skipped" if skip_tests() else "passed"}')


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


if __name__ == '__main__':
    enable_default_colors()
    set_colors(heading='bold gold', command='bold green')
    asyncio.run(LiveCLI().run())
```

## How it works

- C2E reads `__args__` from the source of your function, before the function ever runs. It
  must therefore be a plain string.
- `production` does not list `--skip-tests`, so its help does not show it. The command
  still has the flag, which is why the handler refuses the combination itself.
- `set_colors()` changes the look of all help screens and messages. The styles are listed in
  [Help and colors](../../help-and-colors.md#colors).

## Next

[05 · Shell commands](05-shell-commands.md): use the same commands without the console.
