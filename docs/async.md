# Async

Handlers can be regular functions or `async def`. Both are registered the same way:

```python
import asyncio

from c2e import command


@command('nap')
async def nap(cli, seconds: float = 1):
    '''Sleep for a while'''
    await asyncio.sleep(seconds)
    cli.safePrint('Good morning')
```

## Where handlers run

| Handler | Runs in | Use it for |
| --- | --- | --- |
| `def` | a worker thread | blocking work: files, `requests`, `input()` |
| `async def` | the event loop that runs `LiveCLI.run()` | anything with `await`, `asyncio.create_task()`, connections and locks that belong to your loop |

- A blocking call in an `async def` handler stops the whole application. Use a `def`
  handler, or `await asyncio.to_thread(...)`.
- A `def` handler is not on the loop's thread. `asyncio.create_task()` fails there, and
  most asyncio objects must not be touched. Make the handler `async def`, or use
  `asyncio.run_coroutine_threadsafe()`.

Either way the console waits for the handler before it runs the next line.

## Background work

To keep something running while the user goes on typing, start a task and return:

```python
@command('monitor')
async def monitor(cli):
    '''Report the load in the background'''
    seconds = every()                       # copy params and flags first
    cli.job = asyncio.create_task(report_load(cli, seconds))


@monitor.param('every', type=float, default=5.0)
def _every(value):
    '''Seconds between reports'''
    return value
```

- **Copy params and flags into variables first.** Their names disappear when the handler
  returns, so `every()` inside `report_load()` would raise a `NameError`.
- Keep a reference to the task (`cli.job`). Python may otherwise discard it, and you need
  it to cancel the work.
- An exception in a task does not reach `on_error()`. Handle it inside the task.

[Tutorial 07](tutorials/applications/07-background-jobs.md) builds this step by step.

## Calling commands yourself

| Called from | `cli.onecmd('nap 2')` |
| --- | --- |
| regular code | runs the handler to its end and returns its result |
| a running event loop, `def` handler | the same, blocking the loop meanwhile |
| a running event loop, `async def` handler | returns an awaitable: `await cli.onecmd('nap 2')` |

The same goes for `run_argv()`.
