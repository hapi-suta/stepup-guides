# How a Python Project Is Put Together

Module 03 gave you functions. This module turns them into a tool someone else can install and run. Each idea starts from something you already know from PostgreSQL.

Each part is one idea. Read it, think about the question at the end, then say *next*.

## A path is a value

Path("~/agentic-ai") is not just text. It is a *Path*: a value that knows it is a location.

home / "agentic-ai" / "data" joins the parts with the right slashes.

.name, .suffix and .parent take it apart.

.exists() asks the disk.

**Read the docs:** [pathlib](https://docs.python.org/3.12/library/pathlib.html)

## The tilde is a shell thing

When you type ~ at the prompt, bash swaps it for /home/ec2-user before the command starts.

Python does not.

To Python, "~/agentic-ai" is a folder whose name starts with ~.

.expanduser() does the swap on purpose.

*Think:* a config file says "~/logs/pg.log". Who reads that file, bash or Python?

**Read the docs:** [Path.expanduser](https://docs.python.org/3.12/library/pathlib.html#pathlib.Path.expanduser)

## A file is bytes

On disk there is no text, only bytes.

An *encoding* is the agreement that turns bytes into letters.

é is two bytes in UTF-8 and one byte in Latin-1.

Read with the wrong agreement and Python refuses: UnicodeDecodeError.

It is a database created as LATIN1 and a client sending UTF-8.

So you always write encoding="utf-8".

**Read the docs:** [Standard encodings](https://docs.python.org/3.12/library/codecs.html#standard-encodings)

## with closes the door

with open(path) as f: opens the file.

When the indented block ends, the file is closed. Even if something failed inside.

Closing also pushes what you wrote out to the file.

Forget to close, and the last part of your report may never arrive.

**Read the docs:** [The with statement](https://docs.python.org/3.12/reference/compound_stmts.html#the-with-statement)

## "w" empties the file first

open(path, "w") makes the file empty the moment it opens.

Before you write a single byte.

Crash right then, and yesterday's good report is gone.

It is an UPDATE with no transaction.

*Think:* the on-call engineer opens the report while your tool is writing it. What do they see?

## Write aside, then swap

The safe way has two moves.

Write the whole new report to a temporary file next to it.

Then os.replace() swaps it into the real name in one step.

A reader sees the old report or the new one. Never half.

It is BEGIN, then COMMIT.

**Read the docs:** [os.replace](https://docs.python.org/3.12/library/os.html#os.replace)

## Missing or not allowed

No such file: FileNotFoundError.

Not allowed to read it: PermissionError.

Both are kinds of OSError.

So one except OSError handles both.

**Read the docs:** [OS exceptions](https://docs.python.org/3.12/library/exceptions.html#os-exceptions)

## JSON is text with types

JSON looks like a Python dictionary, but it is text.

json.loads() turns the text into Python values.

json.dumps() turns them back into text.

Unlike a log line, JSON keeps its types: 450 arrives as a number, "450" as text.

true, false and null become True, False and None.

It is the same JSON as a jsonb column.

**Read the docs:** [json](https://docs.python.org/3.12/library/json.html)

## One object per line

*JSON Lines* is a file with one complete JSON object on each line.

You read it one line at a time, like rows from a COPY file.

One bad line does not have to spoil the others.

Your runs.jsonl is JSON Lines. So are most eval datasets.

## Parsing is not validating

*Parsing* asks: is this well-formed JSON?

*Validating* asks: does it have what my code needs, with the right types?

An alarm can parse perfectly and still have no NewStateValue.

It is a row that fits the table's syntax but breaks a NOT NULL constraint.

*Think:* a model returns {"top": "5"}. Did it pass parsing? Did it pass validating?

## Settings in layers

PostgreSQL takes a setting from its default, then postgresql.conf, then a SET in your session.

The later layer wins.

Your tool does the same: defaults, then a config file, then an environment variable.

The code never needs editing to run on another server.

**Read the docs:** [PostgreSQL: Setting Parameters](https://www.postgresql.org/docs/current/config-setting.html)

## Refuse what you do not know

A setting the code does not know is a typo, or something that does not belong.

"tpo": 5 is a typo of top.

"password": "..." does not belong in a config file at all.

Fail loudly with the setting's name. Silently ignoring it is how a typo runs in production for a year.

## Secrets live in the environment

A config file gets copied, committed and pasted into tickets.

Keys and passwords do not go in it.

They come from the environment, the way your LLM key comes from ~/.suta-llm.env.

os.environ reads them. The code never contains them.

**Read the docs:** [os.environ](https://docs.python.org/3.12/library/os.html#os.environ)

## Module, package

A *module* is one .py file. logparse.py is the module logparse.

A *package* is a folder of modules with an __init__.py inside.

pgoncall/config.py is the module pgoncall.config.

Like a schema: pgoncall.config is a qualified name, like public.orders.

**Read the docs:** [Python tutorial: Packages](https://docs.python.org/3.12/tutorial/modules.html#packages)

## Imports follow the files

Move a module into a package and every import of it breaks.

ModuleNotFoundError: Python searched everywhere it looks and did not find that name.

The fix is the qualified name: from pgoncall.config import load_config.

*Think:* why did the code inside the three modules not need changing when they moved?

## Run, or import

Python sets __name__ to "__main__" only in the file you run.

In a file that is imported, __name__ is the module's name.

if __name__ == "__main__": means "only when run directly".

That is what lets a test import main() without starting the program.

**Read the docs:** [__main__](https://docs.python.org/3.12/library/__main__.html)

## pyproject.toml describes the project

pyproject.toml says what the package is called, what it needs, and which command it adds.

pip reads it to install the package.

pgoncall = "pgoncall.cli:main" creates a command that calls main() in pgoncall/cli.py.

**Read the docs:** [Writing your pyproject.toml](https://packaging.python.org/en/latest/guides/writing-pyproject-toml/)

## Editable and clean installs

pip install -e . points the environment at your folder. Every save is live.

pip install into an empty environment copies the package, as on a new server.

If it runs there, it does not only work on your machine.

**Read the docs:** [pip: Local project installs](https://pip.pypa.io/en/stable/topics/local-project-installs/)

## Arguments, not edits

argparse turns the words after a command into named settings.

--top 2 becomes args.top, already converted to a number.

Words it does not expect get a usage message, not a traceback.

It is psql --help, written by you.

**Read the docs:** [argparse](https://docs.python.org/3.12/library/argparse.html)

## stdout and stderr

A command has two outputs.

*stdout* is for the result. Another program may read it.

*stderr* is for messages to the person. Errors go here.

Mix them, and a script reading your JSON trips over an error sentence.

## Exit codes

Every command ends with a number the shell keeps in $?.

0 means it worked. 1 means it ran and failed. 2 means it was called wrong.

Scripts, cron and your agent loop read the number, not the words.

*Think:* your tool prints "ERROR" but exits 0. What does a cron job conclude?

## What to carry into the tutorials

Paths are values. ~ belongs to the shell.

Say the encoding.

Write aside, then swap.

Parse, then validate.

Settings come from outside the code. Secrets come from the environment.

A package has a name, an entry point and an exit code.
