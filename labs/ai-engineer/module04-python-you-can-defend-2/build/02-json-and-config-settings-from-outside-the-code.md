# Build 02: JSON and Config: Settings From Outside the Code

**Objective:** Read and write JSON, read a JSON Lines file of CloudWatch alarms and see that parsing is not validating, then write `load_config`, which builds the tool's settings from defaults, a config file and environment variables, and refuses settings it does not understand.

**Estimated Time:** 50-60 minutes

**Prerequisites:**
- Build 01 finished (`report.py` defines `write_report` and its tests pass)

---

## What you are building

Today the log path is written inside `logparse.py`. On another server, or for another log, someone has to edit your code. Real tools read their settings from outside the code, in layers, the same way PostgreSQL does:

| Layer | pgoncall | PostgreSQL | Wins over |
|---|---|---|---|
| 1. Defaults | `DEFAULTS` in `config.py` | the built-in default of each parameter | nothing |
| 2. Config file | `~/agentic-ai/pgoncall.json` | `postgresql.conf` | the defaults |
| 3. Environment | `PGONCALL_LOG` | `SET` in a session, or `PGOPTIONS` | the file and the defaults |

**Read the docs:** [PostgreSQL docs: Setting Parameters](https://www.postgresql.org/docs/current/config-setting.html)

---

## Step 1 - Go to the course folder

On your **ai-lab** server, as **ec2-user**:

```bash
cd ~/agentic-ai
```

---

## Step 2 - Paste the alarm data

This is a data file, so it is pasted. Still on **ai-lab**, as **ec2-user**, inside `~/agentic-ai`:

```bash
cat > data/alarms.jsonl <<'EOF'
{"AlarmName": "pg-prod-cpu-high", "NewStateValue": "ALARM", "OldStateValue": "OK", "StateChangeTime": "2026-11-04T02:31:05.000+0000", "Trigger": {"MetricName": "CPUUtilization", "Namespace": "AWS/RDS", "Threshold": 80.0}}
{"AlarmName": "pg-prod-connections-high", "NewStateValue": "ALARM", "OldStateValue": "OK", "StateChangeTime": "2026-11-04T03:05:20.000+0000", "Trigger": {"MetricName": "DatabaseConnections", "Namespace": "AWS/RDS", "Threshold": 450}}
{"AlarmName": "pg-prod-cpu-high", "NewStateValue": "OK", "OldStateValue": "ALARM", "StateChangeTime": "2026-11-04T03:12:05.000+0000", "Trigger": {"MetricName": "CPUUtilization", "Namespace": "AWS/RDS", "Threshold": 80.0}}
{"AlarmName": "pg-prod-storage-low", "OldStateValue": "OK", "StateChangeTime": "2026-11-04T03:20:40.000+0000", "Trigger": {"MetricName": "FreeStorageSpace", "Namespace": "AWS/RDS", "Threshold": 10737418240}}
{"AlarmName": "pg-prod-connections-high", "NewStateValue": "OK", "OldStateValue": "ALARM", "StateChangeTime": "2026-11-04T03:40:20.000+0000", "Trigger": {"MetricName": "DatabaseConnections", "Namespace": "AWS/RDS", "Threshold": 450}}
EOF
```

Five alarm state changes from an RDS database, shaped like the messages CloudWatch sends when an alarm changes state. The format is **JSON Lines**: one complete JSON object per line. Your `logs/runs.jsonl` from Module 01 is the same format, and so are most eval datasets you will meet in Module 05.

**Read the docs:** [Amazon CloudWatch: Using alarms](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/CloudWatch_Alarms.html)

---

## Step 3 - Start the Python prompt

Still on **ai-lab**, as **ec2-user**, inside `~/agentic-ai`:

```bash
python
```

---

## Step 4 - Turn JSON text into Python and back

Still on **ai-lab**, as **ec2-user**, at the Python `>>>` prompt:

```
>>> import json
>>> from pathlib import Path
>>> first = Path("data/alarms.jsonl").read_text(encoding="utf-8").splitlines()[0]
>>> type(first)
>>> alarm = json.loads(first)
>>> type(alarm)
>>> alarm["Trigger"]["MetricName"]
>>> alarm["Trigger"]["Threshold"] + 5
>>> json.dumps({"pid": 5701, "ok": True, "note": None})
```

`json.loads()` (load from a string) turns JSON text into Python values. `alarm["Trigger"]["MetricName"]` looks up a key inside a dictionary that is itself inside a dictionary. `json.dumps()` (dump to a string) goes the other way.

Expected output (yours will differ):

```text
>>> type(first)
<class 'str'>
>>> type(alarm)
<class 'dict'>
>>> alarm["Trigger"]["MetricName"]
'CPUUtilization'
>>> alarm["Trigger"]["Threshold"] + 5
85.0
>>> json.dumps({"pid": 5701, "ok": True, "note": None})
'{"pid": 5701, "ok": true, "note": null}'
```

Unlike a log line, JSON carries its types: `80.0` came back as a number you can add to, without any `int()`. Python's `True` and `None` are written `true` and `null` in JSON. This is the same JSON as a `jsonb` column: `alarm["Trigger"]["MetricName"]` is `doc -> 'Trigger' ->> 'MetricName'`.

**Read the docs:** [json module](https://docs.python.org/3.12/library/json.html), [PostgreSQL docs: JSON types](https://www.postgresql.org/docs/current/datatype-json.html)

---

## Step 5 - JSON that is not JSON

Still at the Python `>>>` prompt:

```
>>> json.loads("{'AlarmName': 'pg-prod-cpu-high'}")
```

This looks like JSON, and it is exactly what a Python dictionary prints as. It is wrong on purpose.

Expected output (yours will differ):

```text
Traceback (most recent call last):
  File "<stdin>", line 1, in <module>
  ...
json.decoder.JSONDecodeError: Expecting property name enclosed in double quotes: line 1 column 2 (char 1)
```

JSON allows only double quotes. A language model asked for JSON produces this mistake, and others, often enough that Module 08 is about handling it. `JSONDecodeError` is a kind of `ValueError`: the right type (a string) with a wrong value.

**Read the docs:** [json.JSONDecodeError](https://docs.python.org/3.12/library/json.html#json.JSONDecodeError)

---

## Step 6 - Parsed is not the same as valid

Still at the Python `>>>` prompt. Type the block, press `Enter` on the empty `...` line to run the loop, then type the last line:

```
>>> states = {}
>>> for line in Path("data/alarms.jsonl").read_text(encoding="utf-8").splitlines():
...     alarm = json.loads(line)
...     states[alarm["NewStateValue"]] = states.get(alarm["NewStateValue"], 0) + 1
...
>>> states
```

The same counting loop as `count_by_severity` in Module 03, over alarm states.

Expected output (yours will differ):

```text
Traceback (most recent call last):
  File "<stdin>", line 3, in <module>
KeyError: 'NewStateValue'
>>> states
{'ALARM': 2, 'OK': 1}
```

Every line was valid JSON, so `json.loads` succeeded every time. The fourth line simply has no `NewStateValue`. **Parsing** answers "is this well-formed JSON?". **Validating** answers "does it have what my code needs, with the right types?". They are different questions, like a row that matches the table's syntax but breaks a `NOT NULL` constraint. `states` stopped at three alarms: the loop died on the fourth.

**Read the docs:** [KeyError](https://docs.python.org/3.12/library/exceptions.html#KeyError)

---

## Step 7 - Leave the Python prompt

Still at the Python `>>>` prompt:

```
>>> exit()
```

---

## Step 8 - Pass a setting from the environment

Still on **ai-lab**, as **ec2-user**, inside `~/agentic-ai`:

```bash
PGONCALL_LOG=/tmp/other.log python -c "import os; print(os.environ.get('PGONCALL_LOG'))"
```

`NAME=value command` sets an environment variable for that one command only. Inside Python, `os.environ` holds the environment as a dictionary, and `.get()` returns `None` if the variable is not set. Run the same `python -c` again without the first part and you get `None`.

Expected output (yours will differ):

```text
/tmp/other.log
```

Your LLM key reaches your code the same way, from `~/.suta-llm.env` into the environment, so it is never written in a file you share.

**Read the docs:** [os.environ](https://docs.python.org/3.12/library/os.html#os.environ)

---

## Step 9 - Write load_config

Still on **ai-lab**, as **ec2-user**, inside `~/agentic-ai`:

```bash
vi config.py
```

Type this, then save and quit.

```python
import json
import os
from pathlib import Path

DEFAULTS = {
    "log_file": str(Path.home() / "agentic-ai" / "data" / "postgresql.log"),
    "top": 3,
}
CONFIG_FILE = Path.home() / "agentic-ai" / "pgoncall.json"


def load_config():
    config = dict(DEFAULTS)
    path = Path(os.environ.get("PGONCALL_CONFIG", CONFIG_FILE))
    if path.exists():
        from_file = json.loads(path.read_text(encoding="utf-8"))
        for key in from_file:
            if key not in DEFAULTS:
                raise ValueError(f"unknown setting {key!r} in {path}")
        config.update(from_file)
    if "PGONCALL_LOG" in os.environ:
        config["log_file"] = os.environ["PGONCALL_LOG"]
    if not isinstance(config["top"], int) or config["top"] < 1:
        raise ValueError(f"top must be a whole number of 1 or more, got {config['top']!r}")
    return config
```

| Line(s) | What it does |
|---|---|
| `DEFAULTS = {...}` | Layer 1: every setting the tool knows, with its default. Names in capitals are constants: set once, never changed |
| `CONFIG_FILE = ...` | Where the config file normally lives |
| `config = dict(DEFAULTS)` | A **copy** of the defaults. Changing `config` must never change `DEFAULTS` itself |
| `os.environ.get("PGONCALL_CONFIG", CONFIG_FILE)` | Lets a test or an operator point at a different config file. If the variable is not set, use the normal one |
| `if path.exists():` | No config file is fine: the defaults are used |
| `from_file = json.loads(...)` | Layer 2: parse the file. Broken JSON raises `JSONDecodeError`, which is what you want |
| `for key in from_file: if key not in DEFAULTS: raise ...` | **Validation.** A setting nobody knows is a typo (`"tpo"`) or something that does not belong here (`"password"`). Failing loudly beats ignoring it |
| `config.update(from_file)` | Copies the file's settings over the defaults |
| `if "PGONCALL_LOG" in os.environ:` | Layer 3: the environment wins over the file |
| `isinstance(config["top"], int)` | **Validation of type.** `isinstance` asks "is this value an `int`?". JSON `5` passes, JSON `"5"` (text) does not |

**Read the docs:** [isinstance()](https://docs.python.org/3.12/library/functions.html#isinstance), [dict.update](https://docs.python.org/3.12/library/stdtypes.html#dict.update)

---

## Step 10 - Load the defaults

Still on **ai-lab**, as **ec2-user**, inside `~/agentic-ai`:

```bash
python -c "from config import load_config; print(load_config())"
```

There is no `pgoncall.json` yet and no `PGONCALL_LOG`, so you get layer 1 only.

Expected output (yours will differ):

```text
{'log_file': '/home/ec2-user/agentic-ai/data/postgresql.log', 'top': 3}
```

---

## Step 11 - Write a config file

Still on **ai-lab**, as **ec2-user**, inside `~/agentic-ai`:

```bash
echo '{"top": 5}' > pgoncall.json
```

`echo` prints the text and `>` writes it into `pgoncall.json`, replacing the file if it exists. The single quotes stop the shell from touching the double quotes inside.

---

## Step 12 - See all three layers

Still on **ai-lab**, as **ec2-user**, inside `~/agentic-ai`:

```bash
PGONCALL_LOG=/tmp/other.log python -c "from config import load_config; print(load_config())"
```

Predict before you run: where will each of the two values come from?

Expected output (yours will differ):

```text
{'log_file': '/tmp/other.log', 'top': 5}
```

`top` came from the file, `log_file` from the environment. Nothing came from the defaults, but they are still there underneath for any setting the other layers leave out.

---

## Step 13 - Write a setting with the wrong type

Still on **ai-lab**, as **ec2-user**, inside `~/agentic-ai`:

```bash
echo '{"top": "5"}' > pgoncall.json
```

The same file, except that `5` is now in quotes.

---

## Step 14 - Load it

Still on **ai-lab**, as **ec2-user**, inside `~/agentic-ai`:

```bash
python -c "from config import load_config; print(load_config())"
```

Expected output (yours will differ):

```text
Traceback (most recent call last):
  File "<string>", line 1, in <module>
  File "/home/ec2-user/agentic-ai/config.py", line 24, in load_config
    raise ValueError(f"top must be a whole number of 1 or more, got {config['top']!r}")
ValueError: top must be a whole number of 1 or more, got '5'
```

The file parsed perfectly. It failed validation, with a message that names the setting and shows the bad value in quotes. Without the check, the `"5"` would travel on and fail much later inside `top_errors`, with an error about comparing text to a number.

---

## Step 15 - Remove the config file

Still on **ai-lab**, as **ec2-user**, inside `~/agentic-ai`:

```bash
rm pgoncall.json
```

Back to defaults, so the next builds start from a known state.

---

## Step 16 - Paste the tests for load_config

This is a supplied test file. Still on **ai-lab**, as **ec2-user**, inside `~/agentic-ai`:

```bash
cat > tests/test_config.py <<'EOF'
import json

import pytest

from config import DEFAULTS, load_config


def use_config(tmp_path, monkeypatch, settings=None):
    path = tmp_path / "pgoncall.json"
    if settings is not None:
        path.write_text(json.dumps(settings), encoding="utf-8")
    monkeypatch.setenv("PGONCALL_CONFIG", str(path))
    monkeypatch.delenv("PGONCALL_LOG", raising=False)


def test_no_config_file_gives_the_defaults(tmp_path, monkeypatch):
    use_config(tmp_path, monkeypatch)
    assert load_config() == DEFAULTS


def test_file_overrides_only_what_it_names(tmp_path, monkeypatch):
    use_config(tmp_path, monkeypatch, {"top": 5})
    config = load_config()
    assert config["top"] == 5
    assert config["log_file"] == DEFAULTS["log_file"]


def test_environment_overrides_the_file(tmp_path, monkeypatch):
    use_config(tmp_path, monkeypatch, {"log_file": "/from/file.log"})
    monkeypatch.setenv("PGONCALL_LOG", "/from/env.log")
    assert load_config()["log_file"] == "/from/env.log"


def test_unknown_setting_is_rejected(tmp_path, monkeypatch):
    use_config(tmp_path, monkeypatch, {"tpo": 5})
    with pytest.raises(ValueError, match="tpo"):
        load_config()


def test_top_as_text_is_rejected(tmp_path, monkeypatch):
    use_config(tmp_path, monkeypatch, {"top": "5"})
    with pytest.raises(ValueError, match="top"):
        load_config()


def test_top_below_one_is_rejected(tmp_path, monkeypatch):
    use_config(tmp_path, monkeypatch, {"top": 0})
    with pytest.raises(ValueError):
        load_config()


def test_broken_json_is_rejected(tmp_path, monkeypatch):
    use_config(tmp_path, monkeypatch)
    (tmp_path / "pgoncall.json").write_text("{'top': 5}", encoding="utf-8")
    with pytest.raises(ValueError):
        load_config()


def test_defaults_are_never_changed(tmp_path, monkeypatch):
    use_config(tmp_path, monkeypatch, {"top": 9})
    load_config()
    assert DEFAULTS["top"] == 3
EOF
```

| Line(s) | What it does |
|---|---|
| `monkeypatch` | A pytest helper that changes something for one test and puts it back afterwards. Here it sets and removes environment variables, so a test never sees your real `pgoncall.json` or a `PGONCALL_LOG` you exported |
| `monkeypatch.setenv("PGONCALL_CONFIG", str(path))` | Points `load_config` at a config file inside the test's private folder |
| `pytest.raises(ValueError, match="tpo")` | The code must raise `ValueError`, **and** its message must contain `tpo`. A vague message fails the test |

**Read the docs:** [pytest: monkeypatch](https://docs.pytest.org/en/stable/how-to/monkeypatch.html), [pytest.raises with match](https://docs.pytest.org/en/stable/how-to/assert.html#assertions-about-expected-exceptions)

---

## Step 17 - Run the config tests

Still on **ai-lab**, as **ec2-user**, inside `~/agentic-ai`:

```bash
python -m pytest -q tests/test_config.py
```

Expected output (yours will differ):

```text
........                                                                 [100%]
8 passed in 0.03s
```

---

## Step 18 - Write a ninth test yourself

<!-- solo -->

No code is given for this step. Still on **ai-lab**, as **ec2-user**, inside `~/agentic-ai`:

```bash
vi tests/test_config.py
```

At the bottom, write a test named `test_password_in_config_is_rejected`. Its claim: a config file containing `{"password": "s3cret"}` makes `load_config` raise `ValueError`, and the message names `password`. Use `use_config` and copy the shape of `test_unknown_setting_is_rejected`. Save and quit.

Then answer in one sentence: why is refusing a `password` setting better than reading it?

---

## Step 19 - Run every test

<!-- solo -->

Still on **ai-lab**, as **ec2-user**, inside `~/agentic-ai`:

```bash
python -m pytest -q
```

Expected output (yours will differ):

```text
............................                                             [100%]
28 passed in 0.04s
```

---

## What you can now explain

- What `json.loads` and `json.dumps` do, and which Python values `true`, `false` and `null` become
- What JSON Lines is, and why one bad line should not have to stop the whole file
- The difference between parsing and validating, with an example of each from this build
- The three layers of `load_config`, which one wins, and the PostgreSQL setting layers they mirror
- Why secrets go in the environment and never in a config file

One weakness to keep in mind: `load_config` checks the **type** of `top`, but it passes `log_file` through exactly as it was written. Ask yourself what happens if someone writes that path the way they would type it in a shell.
