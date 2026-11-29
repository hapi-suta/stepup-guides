# Build 04: Write It Yourself: pgoncall summary

**Objective:** Write the `pgoncall summary` command alone, from a specification and a set of tests, using `argparse`. Nobody gives you the code. You are done when the tests pass, the command works from the shell with the right exit codes, and you can explain every argument.

**Estimated Time:** 60-90 minutes

**Prerequisites:**
- Build 03 finished (`pgoncall` runs from `/tmp` and every test passes)

---

## How this tutorial works

The same as Module 03's last build: a requirement and a way to check it, no code. The function you write glues together everything from Builds 01 to 03, so most of the work is deciding which piece goes where.

- Do not ask an AI to write the command. Ask it to explain an error message or an `argparse` feature if you need to, and check its answer against the official documentation linked below.
- Run the tests often. Each failing test is the next instruction.

---

## The specification

Replace `main()` in `pgoncall/cli.py` with `main(argv=None)`, built on `argparse`.

```text
pgoncall summary [--log PATH] [--top N] [--format text|json] [--output PATH]
```

| Rule | Detail |
|---|---|
| Arguments | `main(argv)` parses `argv`, a list such as `["summary", "--top", "2"]`. When `argv` is `None`, it parses the real command line. `summary` is a **subcommand** and is required |
| Settings | Start from `load_config()`. `--log` replaces the config's `log_file`, `--top` replaces its `top`. An option given on the command line always wins |
| Text output | Printed to stdout, exactly: a line `log: PATH`, a line `records: N` (how many records `load_log` returned), a line `top errors:`, then one line per error from `top_errors`, written as two spaces, the count, two spaces, the message. If there are no errors, the one line `  (none)` instead |
| JSON output | With `--format json`, print one JSON object instead (use `indent=2`) with the keys `log` (text), `records` (number), `by_severity` (the dictionary from `count_by_severity`) and `top_errors` (a list of objects, each with `message` and `count`) |
| Output file | With `--output PATH`, write the same text to that file with `write_report`, and print only `wrote PATH` to stdout |
| Success | `main` returns `0` |
| Unreadable log | If the log file is missing or cannot be read, print one line starting with `pgoncall: ` that names the file to **stderr**, print nothing to stdout, and return `1` |
| Invalid config | If `load_config` raises `ValueError`, print `pgoncall: ` and its message to stderr, and return `1` |
| Usage errors | No subcommand, an unknown option, a `--format` other than `text` or `json`, a `--top` that is not a whole number, or a `--top` below 1: `argparse` prints the usage to stderr and exits with code `2`. `main` may let that `SystemExit` happen |
| Entry point | Keep `if __name__ == "__main__": sys.exit(main())`, so `python -m pgoncall.cli` and the installed `pgoncall` command both work |

For the sample log, `pgoncall summary` must print:

```text
log: /home/ec2-user/agentic-ai/data/postgresql.log
records: 15
top errors:
  3  password authentication failed for user "report_user"
  2  sorry, too many clients already
  1  deadlock detected
```

The three exit codes follow the convention most Unix tools use: `0` it worked, `1` it ran and failed, `2` you called it wrong. `psql` uses the same idea with its own numbers. A script, a cron job or the agent loop reads the code, not the text.

**Read the docs:** [argparse](https://docs.python.org/3.12/library/argparse.html), [Argparse tutorial](https://docs.python.org/3.12/howto/argparse.html), [sys.stderr](https://docs.python.org/3.12/library/sys.html#sys.stderr), [PostgreSQL docs: psql (see Exit Status)](https://www.postgresql.org/docs/current/app-psql.html)

---

## Step 1 - Go to the course folder

On your **ai-lab** server, as **ec2-user**:

```bash
cd ~/agentic-ai
```

---

## Step 2 - Paste the supplied tests

Still on **ai-lab**, as **ec2-user**, inside `~/agentic-ai`:

```bash
cat > tests/test_cli.py <<'EOF'
import json
import os

import pytest

from pgoncall.cli import main

LINES = [
    '2026-11-04 02:31:17 UTC [5701] FATAL:  password authentication failed for user "report_user"',
    "2026-11-04 02:40:00 UTC [1201] LOG:  checkpoint starting: time",
    '2026-11-04 02:31:19 UTC [5702] FATAL:  password authentication failed for user "report_user"',
    "2026-11-04 02:52:38 UTC [5844] ERROR:  deadlock detected",
    "2026-11-04 03:05:12 UTC [5901] FATAL:  sorry, too many clients already",
]


@pytest.fixture
def log(tmp_path, monkeypatch):
    monkeypatch.setenv("PGONCALL_CONFIG", str(tmp_path / "no-config.json"))
    monkeypatch.delenv("PGONCALL_LOG", raising=False)
    path = tmp_path / "postgresql.log"
    path.write_text("\n".join(LINES) + "\n", encoding="utf-8")
    return path


def test_text_summary(log, capsys):
    assert main(["summary", "--log", str(log)]) == 0
    out = capsys.readouterr().out
    assert out == (
        f"log: {log}\n"
        "records: 5\n"
        "top errors:\n"
        '  2  password authentication failed for user "report_user"\n'
        "  1  deadlock detected\n"
        "  1  sorry, too many clients already\n"
    )


def test_top_limits_the_errors(log, capsys):
    assert main(["summary", "--log", str(log), "--top", "1"]) == 0
    out = capsys.readouterr().out
    assert out.endswith('top errors:\n  2  password authentication failed for user "report_user"\n')


def test_json_format(log, capsys):
    assert main(["summary", "--log", str(log), "--format", "json"]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result == {
        "log": str(log),
        "records": 5,
        "by_severity": {"FATAL": 3, "LOG": 1, "ERROR": 1},
        "top_errors": [
            {"message": 'password authentication failed for user "report_user"', "count": 2},
            {"message": "deadlock detected", "count": 1},
            {"message": "sorry, too many clients already", "count": 1},
        ],
    }


def test_top_comes_from_the_config_file(log, tmp_path, monkeypatch, capsys):
    config = tmp_path / "pgoncall.json"
    config.write_text('{"top": 1}', encoding="utf-8")
    monkeypatch.setenv("PGONCALL_CONFIG", str(config))
    assert main(["summary", "--log", str(log), "--format", "json"]) == 0
    assert len(json.loads(capsys.readouterr().out)["top_errors"]) == 1


def test_log_comes_from_the_config_when_not_given(log, monkeypatch, capsys):
    monkeypatch.setenv("PGONCALL_LOG", str(log))
    assert main(["summary"]) == 0
    assert capsys.readouterr().out.startswith(f"log: {log}\nrecords: 5\n")


def test_output_writes_the_report_to_a_file(log, tmp_path, capsys):
    target = tmp_path / "summary.txt"
    assert main(["summary", "--log", str(log), "--output", str(target)]) == 0
    assert capsys.readouterr().out == f"wrote {target}\n"
    assert target.read_text(encoding="utf-8").startswith(f"log: {log}\nrecords: 5\n")


def test_missing_log_exits_1_with_a_message(log, tmp_path, capsys):
    missing = tmp_path / "nope.log"
    assert main(["summary", "--log", str(missing)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith("pgoncall: ")
    assert str(missing) in captured.err


@pytest.mark.skipif(os.geteuid() == 0, reason="root can read any file")
def test_unreadable_log_exits_1(log, capsys):
    log.chmod(0)
    try:
        assert main(["summary", "--log", str(log)]) == 1
    finally:
        log.chmod(0o644)
    assert capsys.readouterr().err.startswith("pgoncall: ")


def test_bad_config_exits_1(log, tmp_path, monkeypatch, capsys):
    config = tmp_path / "pgoncall.json"
    config.write_text('{"tpo": 1}', encoding="utf-8")
    monkeypatch.setenv("PGONCALL_CONFIG", str(config))
    assert main(["summary", "--log", str(log)]) == 1
    assert "tpo" in capsys.readouterr().err


def test_top_below_one_is_a_usage_error(log):
    with pytest.raises(SystemExit) as stopped:
        main(["summary", "--log", str(log), "--top", "0"])
    assert stopped.value.code == 2


def test_unknown_format_is_a_usage_error(log):
    with pytest.raises(SystemExit) as stopped:
        main(["summary", "--log", str(log), "--format", "xml"])
    assert stopped.value.code == 2


def test_no_command_is_a_usage_error(log):
    with pytest.raises(SystemExit) as stopped:
        main([])
    assert stopped.value.code == 2
EOF
```

Twelve tests, one or more for each rule in the specification. Read them before you write anything. Three pytest features in them are new:

| Feature | What it does |
|---|---|
| `@pytest.fixture` and `def log(...)` | A **fixture**: set-up code that pytest runs for every test that names it as an argument. This one writes a five-line log into the test's private folder, points `PGONCALL_CONFIG` at a file that does not exist and removes `PGONCALL_LOG`, then hands the test the log's path |
| `capsys` | Captures everything printed during the test. `capsys.readouterr().out` is what went to stdout, `.err` what went to stderr |
| `pytest.raises(SystemExit) as stopped` | Catches the exit `argparse` makes on a usage error, so the test can check `stopped.value.code` |

**Read the docs:** [pytest: fixtures](https://docs.pytest.org/en/stable/how-to/fixtures.html), [pytest: capturing output (capsys)](https://docs.pytest.org/en/stable/how-to/capture-stdout-stderr.html)

---

## Step 3 - Run the tests and watch them fail

Still on **ai-lab**, as **ec2-user**, inside `~/agentic-ai`:

```bash
python -m pytest -q tests/test_cli.py
```

Expected output (yours will differ):

```text
FFFFFFFFFFFF                                                             [100%]
=================================== FAILURES ===================================
______________________________ test_text_summary _______________________________
...
E       TypeError: main() takes 0 positional arguments but 1 was given
...
FAILED tests/test_cli.py::test_no_command_is_a_usage_error - TypeError: main() takes 0 positional arguments but 1 was given
12 failed in 0.13s
```

Your `main()` from Build 03 takes no arguments, so every test that calls `main([...])` fails with a `TypeError` before your code does anything. That is the right failure for now.

---

## Step 4 - Write the command

<!-- solo -->

Still on **ai-lab**, as **ec2-user**, inside `~/agentic-ai`:

```bash
vi pgoncall/cli.py
```

Work in small moves, and run the tests in Step 5 after each one:

1. Build a parser with `argparse.ArgumentParser(prog="pgoncall")`, add the `summary` subcommand with its four options, and make `main(argv=None)` call `parse_args(argv)`. Some usage-error tests should pass now. Which ones, and why?
2. Load the config and work out the final log path and `top`.
3. Load the records and print the text output. Handle the unreadable log.
4. Add `--format json`.
5. Add `--output`.

Save and quit after each move, run the tests, then come back here.

---

## Step 5 - Run the tests after every move

<!-- solo -->

Still on **ai-lab**, as **ec2-user**, inside `~/agentic-ai`:

```bash
python -m pytest -q tests/test_cli.py
```

Go back and forth between Step 4 and this step until all twelve tests pass.

**Hints. Read one only after 15 minutes stuck on the same test, and only the next one.**

1. For the subcommand: `parser.add_subparsers(dest="command", required=True)` returns an object whose `.add_parser("summary")` gives you a parser to add the four options to.
2. For `--top`: `add_argument("--top", type=int)` makes argparse convert the text and reject `abc` by itself. A value below 1 is your rule, not argparse's: `parser.error("...")` prints a usage error and exits with `2`.
3. For "the command line wins": an option that was not given is `None`. Use the option if it is not `None`, otherwise the config value.
4. For stderr: `print(..., file=sys.stderr)`. For a missing or unreadable file, remember which one exception covers both (Build 01, Step 12).
5. For the text output: the report must end with exactly one newline. Build the lines in a list and join them, then decide what `print` adds.

---

## Step 6 - All tests pass

Still on **ai-lab**, as **ec2-user**, inside `~/agentic-ai`:

```bash
python -m pytest -q
```

Expected output (yours will differ):

```text
........................................                                 [100%]
40 passed in 0.06s
```

The tests from Module 03 and Builds 01 to 03 still pass. The new command did not break any piece it is built from.

---

## Step 7 - Run it on the real log

Still on **ai-lab**, as **ec2-user**, inside `~/agentic-ai`:

```bash
pgoncall summary
```

Expected output (yours will differ):

```text
log: /home/ec2-user/agentic-ai/data/postgresql.log
records: 15
top errors:
  3  password authentication failed for user "report_user"
  2  sorry, too many clients already
  1  deadlock detected
```

It matches the specification. No `pip install` was needed after your change: the editable install from Build 03 runs whatever is in `pgoncall/cli.py` now.

---

## Step 8 - Ask for JSON

Still on **ai-lab**, as **ec2-user**, inside `~/agentic-ai`:

```bash
pgoncall summary --format json --top 2
```

Expected output (yours will differ):

```text
{
  "log": "/home/ec2-user/agentic-ai/data/postgresql.log",
  "records": 15,
  "by_severity": {
    "LOG": 5,
    "ERROR": 2,
...
}
```

The output goes on for another 16 lines: the rest of `by_severity` and the two `top_errors`. This is the output a program, or a model, should get: no parsing of spaces and colons, just keys and types.

---

## Step 9 - Point it at a log that does not exist

Still on **ai-lab**, as **ec2-user**, inside `~/agentic-ai`:

```bash
pgoncall summary --log /var/log/no-such.log
```

Expected output (yours will differ):

```text
pgoncall: cannot read log /var/log/no-such.log: No such file or directory
```

One line, no traceback. A traceback is for the person who wrote the code. The person running the command gets a sentence.

---

## Step 10 - Read the exit code

Still on **ai-lab**, as **ec2-user**, inside `~/agentic-ai`:

```bash
echo $?
```

`$?` is the exit code of the last command the shell ran: the `pgoncall` in Step 9.

Expected output (yours will differ):

```text
1
```

---

## Step 11 - Call it wrong

Still on **ai-lab**, as **ec2-user**, inside `~/agentic-ai`:

```bash
pgoncall summary --top 0
```

Expected output (yours will differ, depending on which parser you called `error()` on):

```text
usage: pgoncall [-h] {summary} ...
pgoncall: error: --top must be 1 or more
```

---

## Step 12 - Read that exit code

Still on **ai-lab**, as **ec2-user**, inside `~/agentic-ai`:

```bash
echo $?
```

Expected output (yours will differ):

```text
2
```

`1` in Step 10 said "the command ran and the job failed". `2` says "the command was called wrong". A cron job that gets `2` should page whoever wrote the cron job, not the DBA.

---

## Step 13 - From a blank file

<!-- solo -->

Close your editor. Set a timer for 15 minutes. In a new file, `scratch_report.py`, write `write_report` from Build 01 from memory, without opening `pgoncall/report.py`.

Still on **ai-lab**, as **ec2-user**, inside `~/agentic-ai`:

```bash
vi scratch_report.py
```

---

## Step 14 - Check your blank-file version

Still on **ai-lab**, as **ec2-user**, inside `~/agentic-ai`:

```bash
python -c "from scratch_report import write_report; print(write_report('ok\n', '/tmp/scratch-report.txt'))"
```

Expected output (yours will differ):

```text
/tmp/scratch-report.txt
```

If you could not finish in 15 minutes, do it again tomorrow until you can. Then ask yourself whether your version cleans up the `.tmp` file when the write fails. The check for this step does.

---

## Defend it

Answer these aloud, as if to an interviewer, without looking at your code. Then check each answer against the code.

1. Walk through `pgoncall summary --top 2 --format json` from the moment the shell starts the command to the moment the exit code reaches the shell. Name every function involved, in order.
2. Why does an unreadable log return `1` from `main`, while `--top 0` raises `SystemExit(2)`? Would it be better if both returned?
3. `PGONCALL_LOG` is set, the config file has a `log_file`, and you pass `--log`. Which one is used, and which line of your code decides it?
4. A teammate wants `pgoncall summary` to keep working when the log is missing, printing `records: 0`. Argue against it, then name the one case where you would agree.

Record your answers or give them live. Your tutor scores each one 0 to 4 against this scale; you do not score yourself: 0 could not start, 1 recognised the idea, 2 explained it, 3 explained it and could change the code, 4 could rebuild it from a blank file and argue for the design. Anything below 3, do again tomorrow.

---

## What you can now explain

- How `argparse` turns a list of words into named settings, and what it does with words it does not expect
- How the command line, the environment, the config file and the defaults combine, and which wins
- Why errors go to stderr and results to stdout
- What exit codes `0`, `1` and `2` mean, and who reads them
