# The Config That Works on One Server

**Severity:** P2 - High (the on-call summary command fails on every run)
**Expected Recovery Time:** 25-40 minutes
**Server:** ai-lab, user ec2-user

## Objective

`pgoncall summary` fails on the on-call server and works on another. Nobody changed your code. Find out from the error and the files what is different, decide where the fix belongs, fix it without weakening the validation you built in Build 02, and add a test so it cannot come back.

---

## Alert

```text
ALERT: pgoncall summary fails on the on-call server
It works on Prof. Happy's server. Same code, same
version. The only change: the ops team rolled out a
config file so every server shows the top 5 errors.
```

Prof. Happy starts the scenario by running `inject.sh` on your server. Do not read `inject.sh` first.

---

## Key Concepts for Revision

- **Configuration is input.** A config file is data your program reads, written by someone else, in a format they think is obvious. Treat it like any other input: parse it, validate it, and expect it to be written the way people write things.
- **The shell does things your program does not.** Typed at a prompt, `~` becomes your home folder, because bash expands it before the command runs. Inside a JSON file, nobody expands it.
- **"Works on my machine" is a difference you have not found yet.** Two servers, same code, different result: list what is different (files, environment variables, users, folders) and test each difference.
- **Fix the cause in one place.** A path can reach your code from the defaults, the file or the environment. A fix in only one of those layers leaves the others broken.

---

## Investigate

Work on **ai-lab** as **ec2-user**, inside `~/agentic-ai`. Reproduce the symptom:

```bash
pgoncall summary
```

Then read the exit code:

```bash
echo $?
```

Expected output of both commands (yours will differ):

```text
pgoncall: cannot read log ~/agentic-ai/data/postgresql.log: No such file or directory
1
```

Write down the message and the code. The message names a file. Now check whether that file exists:

```bash
ls -l ~/agentic-ai/data/postgresql.log
```

Expected output (yours will differ):

```text
-rw-r--r-- 1 ec2-user ec2-user 1304 Nov 29 05:43 /home/ec2-user/agentic-ai/data/postgresql.log
```

The file is there, and you can read it. So why can `pgoncall` not? Look at exactly what the message said, character by character, and compare it with what `ls` printed. Then look at what changed on this server:

```bash
cat pgoncall.json
```

---

## Find the root cause

Answer these before you touch any code:

1. Which layer of `load_config` supplied the log path that failed: the defaults, the file, or the environment? How can you prove it with one command?
2. Why did `ls ~/agentic-ai/data/postgresql.log` work when your program, given the same text, did not? Which program did the work that yours did not do?
3. Is the config file wrong? The ops team says `~/...` is how everyone writes a path. Who should change: them or your code?
4. If someone sets `PGONCALL_LOG='~/agentic-ai/data/postgresql.log'` in a cron job, does your fix need to cover that too?

Hint, if you are stuck after 15 minutes: start the Python prompt and try `Path("~/agentic-ai").exists()`. You did exactly this in Build 01, Step 4.

---

## Fix it

Two fixes are tempting and both are wrong:

- Editing `pgoncall.json` to use `/home/ec2-user/...`. It works on this server, the next rollout puts the `~` back, and the next server's user is not `ec2-user`.
- Removing the validation from `load_config` or catching the error and carrying on with the default log. Then the tool silently reads a different log than the one configured.

The fix belongs in your code, in **one** place that every log path passes through, whether it came from the defaults, the file or `PGONCALL_LOG`. You decide where that place is.

```bash
vi pgoncall/config.py
```

Or `vi pgoncall/cli.py`, if that is where you decided the fix belongs. Then check the file is still valid Python:

```bash
python -m py_compile pgoncall/config.py
```

No output means it compiled. Run it again:

```bash
pgoncall summary
```

---

## Add the test that would have caught it

Open the test file for the place you fixed:

```bash
vi tests/test_config.py
```

Write one new test: a config file whose `log_file` starts with `~/` must give a path that does not start with `~`, and that points into your home folder. Use `use_config`, and compare against `Path.home()`.

Run everything:

```bash
python -m pytest -q
```

Every test must pass, including the old ones.

---

## Prove it is fixed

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
  1  duplicate key value violates unique constraint "employees_email_key"
```

Four errors, because the config asks for the top 5 and the sample log has only four different ones. Then tell SutaAI it is fixed. Prof. Happy's `validate.sh` checks what your command does, not how it is written.

Expected validator result (yours will differ):

```text
== Validating: The Config That Works on One Server ==
  PASS  the rolled-out config is still in place, unchanged
  PASS  pgoncall summary works with it, from any folder
  PASS  the top setting from the config is used (4 distinct errors shown)
  PASS  a ~ path in a config file is really read (a different 3-line log)
  PASS  a ~ in PGONCALL_LOG works too (the fix is not only in the file layer)
  PASS  a log that really is missing still fails: exit 1, one line on stderr naming it
  PASS  an unknown setting is still rejected (validation was not removed)
  PASS  all your tests pass
  PASS  you added a test for this incident
  (the rolled-out pgoncall.json has been removed; the defaults apply again)
== RESOLVED: 9 passed ==
```

When every check passes, the validator puts your config back the way it was before the scenario, so later modules start from the same state.

---

## Post-incident questions

1. The code did not change, the data did not change, and the tool broke. What changed, and what does that tell you about where to look first next time?
2. Your error message printed the path exactly as it was configured. Did that help you find the cause? What would you add to the message now?
3. Where did you put the fix, and what is the argument for the other place? Name one thing that is easier to test in each.
4. `--log ~/agentic-ai/data/postgresql.log` typed at the prompt always worked, even before your fix. Why? Is there a way to call it where it would not have worked?
5. A config value that is a path, a number of seconds, a size in MB: which of them would you check at load time, and which only when used? Use one example from PostgreSQL's own settings to argue your answer.
