# 06 · Your own console

This builds on [track 1](../README.md#track-1-the-basics), especially the `LiveCLI` subclass
of [03](../basics/03-subcommands.md).

## What you will build

A small bank with a prompt, messages that do not look like crashes, and a log file for the
real crashes:

```text
bank> withdraw 500
Sorry: you only have 100
bank> split 0
Error: ZeroDivisionError: integer division or modulo by zero
bank> quit
Goodbye
```

## Step 1: a prompt

C2E does not print one, because many consoles are attached to something that does.
`read_line_raw()` is called whenever C2E wants a line, so print it there:

```python
class BankConsole(LiveCLI):
    prompt = 'bank> '

    def read_line_raw(self):
        print(self.prompt, end='', flush=True)
        return super().read_line_raw()
```

`flush=True` matters: without a line break, Python would hold the text back.

## Step 2: errors you expect

A command that cannot do its job should be able to stop anywhere, also deep inside a helper
function. Raise an exception of your own:

```python
class BankError(Exception):
    '''A problem to show to the user, not a bug.'''


@command('withdraw')
def withdraw(cli, amount: int):
    '''Take money out'''
    if amount > cli.balance:
        raise BankError(f'you only have {cli.balance}')
```

Exceptions from handlers go to `on_error()`. Treat yours differently from the rest:

```python
def on_error(self, line, exc):
    if isinstance(exc, BankError):
        self.safePrint(f'Sorry: {exc}')
        return False
    return super().on_error(line, exc)
```

Returning `False` keeps the console open; a true value would close it.

## Step 3: errors you do not expect

The default `on_error()` prints one line and logs the traceback to the logger `c2e`. If
logging is not set up, Python prints the traceback on the screen. Send it to a file:

```python
logging.basicConfig(filename='bank.log', format='%(asctime)s %(name)s %(message)s')
```

## Step 4: a way out

```python
@command('quit')
def quit_console(cli):
    '''Close the bank'''
    cli.safePrint('Goodbye')
    return True
```

A true return value ends `run()`. The built-in `exit` still works too.

## Complete program

```python
import asyncio
import logging

from c2e import LiveCLI, command, enable_default_colors


class BankError(Exception):
    '''A problem to show to the user, not a bug.'''


class BankConsole(LiveCLI):
    prompt = 'bank> '

    def __init__(self):
        super().__init__()
        self.balance = 100

    def read_line_raw(self):
        print(self.prompt, end='', flush=True)
        return super().read_line_raw()

    def on_error(self, line, exc):
        if isinstance(exc, BankError):
            self.safePrint(f'Sorry: {exc}')
            return False
        return super().on_error(line, exc)


@command('balance')
def balance(cli):
    '''Show the balance'''
    cli.safePrint(f'You have {cli.balance}')


@command('withdraw')
def withdraw(cli, amount: int):
    '''Take money out'''
    if amount > cli.balance:
        raise BankError(f'you only have {cli.balance}')
    cli.balance -= amount
    cli.safePrint(f'Here you go, {cli.balance} left')


@command('split')
def split(cli, people: int):
    '''Divide the balance (try 0 to see an unexpected error)'''
    cli.safePrint(f'{cli.balance // people} each')


@command('quit')
def quit_console(cli):
    '''Close the bank'''
    cli.safePrint('Goodbye')
    return True


if __name__ == '__main__':
    logging.basicConfig(filename='bank.log', format='%(asctime)s %(name)s %(message)s')
    enable_default_colors()
    asyncio.run(BankConsole().run())
```

## How it works

```
run():  read_line_raw() ──► onecmd(line) ──► handler ──► true? stop
             ▲                                  │
             │                              exception ──► on_error() ──► true? stop
             └──────────────────────────────────┴──────────────┘
```

- These methods are the console's extension points: `read_line_raw()` for input,
  `safePrint()` for output, `on_error()` for failures.
- The console survives bugs. `split 0` fails, is logged, and the next command runs.
- Wrong input such as `withdraw lots` never reaches `on_error()`. C2E reports it before the
  handler starts.
- `on_error()` belongs to the console. With `run_argv()` the exception reaches your own code;
  [09](09-server-watcher.md) handles both.

## Next

[07 · Background jobs](07-background-jobs.md): keep working while the user types.
