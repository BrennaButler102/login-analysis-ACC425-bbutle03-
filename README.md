# Login Analysis Lab — Authentication Log Audit

A practice case for **Accounting Information Systems**. You are an external auditor testing the login controls of a SaaS vendor as part of a SOC 2 engagement. You will use Claude Code to build an automated audit "bot" that applies rule-based tests to 1.29 million login attempts, then use Claude in Chat as an "agent" to interpret the anomalies the bot can't resolve on its own.

> **All data here is simulated.** No real employee, company, or university data is in this repository.

## Where your instructions are

**This repo does not contain the assignment itself.** Your instructor distributed `HANDOUT.md` (the step-by-step assignment) and `POLICY.md` (SOC 2 background and the data dictionary) through Blackboard, not GitHub. Download both from there, keep them open alongside this repo, and work through `HANDOUT.md` in order — it tells you exactly when to bring a piece of `POLICY.md` into your Claude Code conversation.

## What is in this repo

| Path | What it is |
|---|---|
| `INTERPRETATION.md` | A template for your written judgment calls. Already here, waiting for you — the bot never touches it. |
| `data/employee_data.csv` | Every employee: username, name, hire date, termination date (blank if still employed). |
| `data/login_log.csv.gz` | 1,292,180 login attempts: who, when, from where, success or failure. **Compressed — see the note below.** |

You will also create `bot.py` (the script Claude Code builds up as you work through `HANDOUT.md`) and `FACTS.md` (everything that script computes — it's regenerated every time `bot.py` runs, so never hand-edit it).

## A note on the log file

`login_log.csv.gz` is gzip-compressed (about 18MB; it decompresses to about 139MB). You don't need to do anything about that yourself — Claude Code can read it directly, compressed, without any unzipping step.

If you're ever curious what the raw file looks like, just ask Claude Code to show you a few rows. You don't need to open it yourself — it's too large for a tool like Excel to handle in full anyway.

## The task in one sentence

Some of this case's questions have one exact right answer; others ask you to set a threshold and defend it. You will do both: a **bot** (a script Claude Code writes) handles every exact-answer question and produces the raw material for the judgment questions, and an **agent** (Claude in Chat, reasoning over what the bot found) handles the "is this actually a problem" calls.

Read `POLICY.md` (from Blackboard) first, then start working through `HANDOUT.md` (also from Blackboard).

## Naming and submitting your fork

Rename your fork to `login-analysis-<course>-<netid>` (e.g. `login-analysis-625-jsmith22`) right after you create it — this is how your instructor tells students apart. Leave the repo **public**; don't add anyone as a collaborator. At the end of the lab, submit your fork's URL on Blackboard. `HANDOUT.md` has the full checklist.

## Attribution

This lab is adapted from the Ernst & Young Foundation's "Cybersecurity: Login Analysis" case study (SCORE no. 19740-231US_2). The original case's questions and data are used with the tooling changed from Alteryx to Claude Code and Claude in Chat.

© 2023 Ernst & Young Foundation (US). All Rights Reserved.
