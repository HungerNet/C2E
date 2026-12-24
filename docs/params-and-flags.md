# Params and flags

Params are named values, flags are on/off switches. Both are optional for the user and can
be typed in any position after the command.

```python
from c2e import command


@command('export')
def export(cli, table):
    '''Export a table'''
    cli.safePrint(f'{table}: {limit()} rows, dry run: {dry_run()}')


@export.param('limit', type=int, default=100)
def _limit(value):
    '''Maximum number of rows'''
    return value


@export.flag('dry-run')
def _dry_run(value):
    '''Only show what would happen'''
    return value
```

| | Console | Shell |
| --- | --- | --- |
| param | `export users limit:5` | `export users --limit 5` |
| flag | `export users --dry-run` | `export users --dry-run` |

## Read them

Inside the handler, call the option's name: `limit()`, `dry_run()`. Hyphens become
underscores.

The name comes from the **decorator** (`'limit'`), not from the function under it. The
examples call that function `_limit` so that it does not look like the thing you call.

- The names exist **only while the handler runs**. Code that outlives it, such as a
  background task, gets a `NameError`. Read the value into a variable first, see
  [Async](async.md#background-work).
- They also work in helper functions of the **same module** as the handler, while the
  handler runs. Pass the value as an argument to helpers in other modules.
- Do not give a handler argument the same name as one of its params or flags: the
  argument hides the option.
- If your module already has a global with that name (`json`, say), calls reach the option
  while the handler runs, attributes such as `json.dumps` keep working, and the global is
  restored afterwards.
- Every invocation sees its own values, also when commands run at the same time or call
  each other.

Linters report `limit` as undefined, because C2E provides it at run time. Silence that
with a comment (`# noqa: F821` for Ruff and Flake8) or for the whole file.

## Params

`@export.param(name, type=str, default=None)`

| Argument | Default | Description |
| --- | --- | --- |
| `name` | required | What users type. Case does not matter at the console. |
| `type` | `str` | Any callable that takes the text. `bool` accepts `yes`/`no` and [the other words](commands.md#conversion). |
| `default` | `None` | The value when the param is not given. Give it in its final type. |

To require a param, list it in the [argument metadata](argument-metadata.md#required-params),
or check for `None` in the handler.

### Transform

The function under the decorator receives the converted value, or the default, and returns
what `limit()` gives you:

```python
@export.param('columns', default='')
def _columns(value):
    '''Comma-separated column names'''
    return [name for name in value.split(',') if name]
```

It runs each time the handler calls `columns()`. Unlike a flag's function it must return
the value: without a `return`, `columns()` is `None`.

### Validate

Raise in `type`, not in the function under the decorator. An error in `type` refuses the
input before the handler starts:

```python
def positive(text):
    number = int(text)
    if number < 1:
        raise ValueError(text)
    return number


@export.param('limit', type=positive, default=100)
def _limit(value):
    '''Maximum number of rows'''
    return value
```

```text
Error: Invalid value '0' for limit (expected positive)
```

The word after "expected" is the name of the callable, so choose one that reads well.

## Flags

A flag is `True` when it was typed and `False` otherwise. Its function can turn that into
something else:

```python
@export.flag('verbose')
def _verbose(value):
    '''Print every row'''
    return 'DEBUG' if value else 'INFO'
```

A function that takes no argument or returns `None` leaves the plain boolean.

## Share options between commands

The decorators return the function unchanged, so you can stack them:

```python
@export.param('format', default='csv')
@report.param('format', default='pdf')
def _format(value):
    '''Output format'''
    return value.lower()
```
