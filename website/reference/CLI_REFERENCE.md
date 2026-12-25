# STAR CLI Reference

Install the project with `python -m pip install -e .`; activate the virtual environment if used.

| Command | Behavior |
|---|---|
| `star FILE.st` | Execute a STAR file. |
| `star run FILE.st` | Execute a STAR file. |
| `star run FILE.st --max-steps 5000` | Set the execution limit. |
| `star run FILE.st --trace` | Trace statements and visible values. |
| `star check FILE.st` | Parse and run basic static diagnostics. |
| `star analyze FILE.st` | Report possible undefined names and duplicate declarations. |
| `star debug FILE.st` | Trace execution and show action frames on error. |
| `star fmt FILE.st` | Print canonical formatting to standard output. |
| `star fmt FILE.st --write` | Rewrite the source using canonical formatting. |
| `star fmt FILE.st --check` | Exit nonzero if formatting changes are needed. |
| `star repl` | Start the multiline interactive prompt. Type `exit` or `quit` to leave. |
| `star docs` | Print the generated standard library reference. |
| `star docs --output PATH` | Write the standard library reference to PATH. |
| `star --version` | Print the interpreter version. |
| `star --help` | Show command help. |

`python -m star_language` remains available and supports the same subcommands.

Standard library modules are imported explicitly. They include `math`, `random`, `text`, `json`, `files`, `time`, `collections`, and `console`; `console.ask(prompt?)` reads one line of terminal input. Run `star docs` for function signatures.

Exit codes: 0 means success; 1 means STAR syntax/runtime error, static-analysis error, or formatting mismatch; 2 means command-line, file-access, or invalid execution-limit error.

When Windows reports that `star` is not recognized, add the active Python installation's Scripts folder to the user PATH and open a new terminal. Find the path with `python -c "import sysconfig; print(sysconfig.get_path('scripts', 'nt_user'))"`.
