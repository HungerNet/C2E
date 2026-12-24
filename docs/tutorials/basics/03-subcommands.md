# 03 · Subcommands

This builds on [02](02-params-and-flags.md): you know arguments, params and flags.

## What you will build

A to-do list with the commands `task add`, `task list` and `task done`:

```text
> task add Buy milk
Added task 1
> task add "Fix the roof" priority:1
Added task 2
> task list
[ ] 2. Fix the roof (priority 1)
[ ] 1. Buy milk (priority 3)
> task done 1
Finished: Buy milk
```

## Step 1: a place for the tasks

The commands have to share one list. Every handler receives the console, so keep it there:

```python
class TodoConsole(LiveCLI):
    def __init__(self):
        super().__init__()
        self.tasks = []
```

Start `TodoConsole().run()` instead of `LiveCLI().run()`, and handlers can use `cli.tasks`.

## Step 2: the group

```python
@command('task', namespace=True)
def task(cli):
    '''Manage your tasks'''
```

This function only provides a name and a description. Once a command has children, its own
body never runs.

## Step 3: the children

```python
@task.child('add')
def add(cli, *words):
    '''Add a task'''
    cli.tasks.append({'text': ' '.join(words), 'priority': priority(), 'done': False})


@add.param('priority', type=int, default=3)
def _priority(value):
    '''1 is the most urgent'''
    return value
```

- A child is a full command: it has its own arguments, params and flags. Note
  `@add.param`, not `@task.param`.
- `*words` accepts any number of arguments, so `task add Buy milk` works without quotes.

## Complete program

```python
import asyncio

from c2e import LiveCLI, command, enable_default_colors


class TodoConsole(LiveCLI):
    def __init__(self):
        super().__init__()
        self.tasks = []


@command('task', namespace=True)
def task(cli):
    '''Manage your tasks'''


@task.child('add')
def add(cli, *words):
    '''Add a task'''
    if not words:
        cli.safePrint('What should the task say?')
        return
    cli.tasks.append({'text': ' '.join(words), 'priority': priority(), 'done': False})
    cli.safePrint(f'Added task {len(cli.tasks)}')


@add.param('priority', type=int, default=3)
def _priority(value):
    '''1 is the most urgent'''
    return value


@task.child('list')
def list_tasks(cli):
    '''Show the open tasks, most urgent first'''
    numbered = sorted(enumerate(cli.tasks, 1), key=lambda item: item[1]['priority'])
    for number, item in numbered:
        if item['done'] and not everything():
            continue
        mark = 'x' if item['done'] else ' '
        cli.safePrint(f'[{mark}] {number}. {item["text"]} (priority {item["priority"]})')


@list_tasks.flag('everything')
def _everything(value):
    '''Include finished tasks'''
    return value


@task.child('done')
def done(cli, number: int):
    '''Finish a task'''
    if not 1 <= number <= len(cli.tasks):
        cli.safePrint(f'There is no task {number}')
        return
    cli.tasks[number - 1]['done'] = True
    cli.safePrint(f'Finished: {cli.tasks[number - 1]["text"]}')


if __name__ == '__main__':
    enable_default_colors()
    asyncio.run(TodoConsole().run())
```

## How it works

- `task` alone answers `Error: Missing subcommand`, `task --help` lists the children, and
  `task add --help` explains one.
- The function for `task list` is called `list_tasks`, because a function called `list`
  would replace Python's own `list` in your module. The name users type and the name of the
  function are independent.
- `task add` with no words is allowed by `*words`, so the handler checks it. Checks that
  depend on your data, such as whether task 9 exists, always belong in the handler.
- Children go one level deep: there is no `task list open`. Use a param or an argument.

## Next

[04 · Help and metadata](04-help-and-metadata.md): explain commands to your users.
