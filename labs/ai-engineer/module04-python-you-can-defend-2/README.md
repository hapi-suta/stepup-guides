# Module 04 - Python You Can Defend II

Part of the AI Engineer track. In Module 03 you wrote functions that run when you are standing in the right folder. In this module you turn them into a tool other people can install and run: files written safely, settings read from outside the code, JSON in and out, a package with a command, `pgoncall summary`, that works from any folder and from a clean environment. The module ends with that command, which you write alone from a specification.

**Environment:** the same **ai-lab** server and `~/agentic-ai` workspace as Module 03, user **ec2-user**. You work on the sample log `data/postgresql.log` and a small file of CloudWatch-style alarms. No LLM calls are made in the builds, so they cost nothing on your key. Only the assignment's Task 3 makes a few calls.

**Time:** 5-7 hours

**You need before you start:** Module 03 finished (`python -m pytest -q` passes, and `logparse.py` defines `parse_line`, `load_log`, `count_by_severity`, `severity_summary` and `top_errors`).

## Concepts
- How a Python Project Is Put Together

## Build
- Build 01 - Files and Paths: Write the Report Safely
- Build 02 - JSON and Config: Settings From Outside the Code
- Build 03 - Modules and Packages: the pgoncall Command
- Build 04 - Write It Yourself: pgoncall summary

## Use
- Assignment 01 - Review the Script, Then Ship the Tool

## Survive
- Challenge 01 - The Config That Works on One Server
