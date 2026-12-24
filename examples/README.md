# Examples

Complete programs that follow the [tutorials](../docs/tutorials/README.md). None of them
needs a network connection or an account.

```bash
pip install c2e
python examples/basics/01_first_console.py
```

| Program | Shows | Tutorial |
| --- | --- | --- |
| [basics/01_first_console.py](basics/01_first_console.py) | commands, arguments, conversion | [01](../docs/tutorials/basics/01-first-console.md) |
| [basics/02_params_and_flags.py](basics/02_params_and_flags.py) | params, flags, validating a value | [02](../docs/tutorials/basics/02-params-and-flags.md) |
| [basics/03_subcommands.py](basics/03_subcommands.py) | subcommands, shared state | [03](../docs/tutorials/basics/03-subcommands.md) |
| [basics/04_help_and_metadata.py](basics/04_help_and_metadata.py) | `__args__`, required params, `set_colors()` | [04](../docs/tutorials/basics/04-help-and-metadata.md) |
| [basics/05_shell_commands.py](basics/05_shell_commands.py) | `run_argv()`, exit codes | [05](../docs/tutorials/basics/05-shell-commands.md) |
| [applications/06_custom_console.py](applications/06_custom_console.py) | a prompt, `on_error()`, logging (writes `bank.log`) | [06](../docs/tutorials/applications/06-custom-console.md) |
| [applications/07_background_jobs.py](applications/07_background_jobs.py) | `async def` commands, background tasks | [07](../docs/tutorials/applications/07-background-jobs.md) |
| [applications/08_testing/](applications/08_testing/) | a program and its tests | [08](../docs/tutorials/applications/08-testing.md) |
| [applications/09_server_watcher.py](applications/09_server_watcher.py) | everything together (writes `servers.json` and `watcher.log`) | [09](../docs/tutorials/applications/09-server-watcher.md) |

The files are written to the folder you start the program from.

The test suite runs every program (`tests/test_examples.py`) and checks that the tutorials show
the same code (`tests/test_docs.py`).
