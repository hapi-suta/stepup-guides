# Review the Script, Then Ship the Tool

## Objective

Review a script an AI assistant wrote and decide what you would change before it ran on a real on-call server. Then add a second command to `pgoncall` yourself, give your agent a tool built on your package, and defend every decision the way you would in a code review.

Commands are given only for pasting the script under review. You know how to edit a file, run a test, install the package and read an exit code. Work in `~/agentic-ai` on **ai-lab** as **ec2-user**. Task 3 makes a few real LLM calls on your key; Tasks 1, 2 and 4 make none.

---

## Task 1 - Review a script an AI wrote

Someone asked an AI assistant for "a script that turns the CloudWatch alarms into a handover note". This is what came back. It is the file under review, so it is pasted. On your **ai-lab** server, as **ec2-user**, inside `~/agentic-ai`:

```bash
cat > handover.py <<'EOF'
#!/usr/bin/env python3
# handover.py - summarise CloudWatch alarms into a handover note
import json, os, sys

ALARMS = "~/agentic-ai/data/alarms.jsonl"
OUT = "/home/ec2-user/agentic-ai/reports/handover.txt"
DB_URL = "postgresql://oncall:Summer2026@pg-prod.internal:5432/postgres"


def load(path=ALARMS, seen=[]):
    try:
        f = open(path)
        for line in f.readlines():
            seen.append(json.loads(line))
    except:
        print("could not read alarms")
    return seen


def firing(alarms):
    result = []
    for a in alarms:
        if a["NewStateValue"] == "ALARM":
            result.append(a["AlarmName"])
    return result


def main():
    alarms = load()
    names = firing(alarms)
    print("DEBUG alarms:", alarms)
    out = open(OUT, "w")
    out.write("Firing alarms: " + ", ".join(names) + "\n")
    out.write("Database: " + DB_URL + "\n")
    print("done")


main()
EOF
```

Read it first. Then run it once with `python handover.py`, read `reports/handover.txt`, and check the exit code.

Write a review, as you would leave it on a pull request:

- Every problem you find, each with the line, what goes wrong, and when it would bite. Aim for at least eight. At least one of them makes the script report something false while it looks like it worked.
- For each problem, which build in Module 03 or Module 04 taught the fix.
- Put them in order: which three would you refuse to merge without, and why those three?
- One thing the script does well enough that you would leave it alone.

Do not rewrite the script. The review is the work.

---

## Task 2 - Add pgoncall alarms

Add a second subcommand to your package: `pgoncall alarms`, which reports from `data/alarms.jsonl`. You decide what it reports, but it must be useful at a handover: an on-call engineer coming on shift should learn from it which alarms are firing **now**.

Decisions you must make, and write down with one reason each:

1. Where the alarm file's path comes from. Does it become a new setting in `load_config`? What happens to `test_no_config_file_gives_the_defaults` if it does?
2. What "firing now" means when the same alarm went to `ALARM` and later back to `OK`.
3. What the command does with the line that has no `NewStateValue`: stop with an error, skip it silently, or skip it and say so. Who needs to know about that line?
4. Which exit code it returns when the file is fine but one line is bad.

Write the tests first, in `tests/test_alarms.py`, then the code. Keep everything that already works working: run the whole suite. Support `--format json` the same way `summary` does.

---

## Task 3 - Give the agent a tool built on your package

Add a tool to `tools.py` called `oncall_summary` that gives the model the same facts as `pgoncall summary --format json`.

There are two ways to build it: import your functions from `pgoncall` and call them, or run the `pgoncall` command with `subprocess` and pass on its output. Pick one. Write three sentences: why that one, what the other would be better at, and what each does when the log is missing.

Write the tool's description for a model that has never seen your code. Then ask the agent: `What went wrong most often last night, and which alarm is still firing?` Show from `logs/tool_calls.jsonl` which tools it called, and say whether the answer is right, checked against your own command's output.

---

## Task 4 - The defence

Do this aloud, without looking at your code first. Record yourself or do it with your tutor.

1. **Explain.** In two minutes, what happens between typing `pgoncall summary` in `/tmp` and the first line appearing? Name the files involved, from `.venv/bin/pgoncall` to `load_log`.
2. **Predict.** Someone writes `{"top": 2, "tpo": 3}` into `pgoncall.json` and runs `pgoncall summary --top 5`. What is printed, where (stdout or stderr), and what is the exit code? Does `--top 5` rescue it? Now try it, then remove the file.
3. **Find the bug.** Which problem from your Task 1 review would also have been caught by a test you already have in this module? Which one would no test you have catch?
4. **Change it.** Your team wants the alarm and log summaries in one handover file, written every 15 minutes by cron. Describe the change, the test you would write first, and how you make sure a reader never sees half a file.

Your tutor scores each part 0 to 4; you do not score yourself: 0 could not start, 1 recognised the idea, 2 explained it, 3 explained it and could change the code, 4 could rebuild it from a blank file and argue for the design. This module is complete when all four are at 3 or above.

---

## Summary: proof to send SutaAI

- Your written review of `handover.py`, in priority order, with the three you would block on
- The output of `python -m pytest -q`, and `pgoncall alarms` in text and JSON
- Your four Task 2 decisions with their reasons
- The `tool_calls.jsonl` lines for the Task 3 run and your three sentences on import versus subprocess
- The recording of your defence, for scoring, and what you will repeat tomorrow
