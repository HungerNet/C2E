'''
Tutorial 03: subcommands that share state. A to-do list.

    python examples/basics/03_subcommands.py
'''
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
