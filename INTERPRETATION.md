# Findings and Interpretation

**Course/NetID:** ACC425, Brenna Butler

This file is entirely yours — `bot.py` never reads or writes it. `FACTS.md`, the CSVs, and the charts are the computed half of this lab; this file is the judgment half. Replace every bracketed placeholder below with your actual answer. A few sentences per item is normally enough.

## Part 2 — Logins by day of week

Yes, it does make sense as we would expect less logins on the weekend and during the week. The chart makes the login data easier to understand and more visible. 

## Part 3 — The failure-rate list
Admin	who was not an employee had		1,277	login in attempts all of which failed. This is odd because it would be weird for an Admin to not have a username and also not be counted as an employee. It seems more like fraudulent behavior because the logins were not working and someone was trying to get it to work. 

**Post-termination logins:** There were 4,595 logins that were after an employees end date. One employee many login attempts about nine years after he was terminated and some of the logins were successful and some were not. This continued for many months.

**Inactive accounts (30+ days, not terminated):** There were two employees who have not logged in in the past 30 days. It shows the last date of login and the time to the login along with the username being AFilon70 and EJeanneau51.

**Non-employee logins:** There were 1,277 logins that do not match with any employee and the failure rate by country cites China at the most. 

## Part 4 — Who deleted the records

Your candidate and one-sentence reasoning:DSketch54 because he was someone who made about 34 attemps a day and then it drops to zero during the 13 gap dates. For example, HJosephson14's records are all still there on those days so the deleted records were not his. If someone deleted records to hide activity, his records would be gone but they are not.  

The agent's take:
Agent's answer: DSketch54 (David Sketch).

DSketch54 is the only one of 472 users with zero recorded activity on all 13 dates where LogEntry numbers are missing, despite averaging about 34 attempts per active day the rest of the period, and he resumes normal activity immediately after each gap window. The 439 deleted records match his own login pattern closely: they fall only in his 11:00–23:59 active hours (0.995 similarity) and run at about 34 per day, the same as his daily volume, which indicates the deleted records were his own and makes him the most likely person to have removed them.

- Do you agree? Yes, I do agree because it flagged the person who had no login entry missing numbers even when he has many attempts during other days throughout the period. 

## Part 5 — Holidays

Your baseline/expectation and what the bot found:

[What did you expect, and what did the bot compute?]

The agent's take:
- Agent's answer: [paste it]
- Do you agree? [yes/no, and why or why not]

## Part 6 — Travel distance

Your threshold and what the bot flagged:

[What threshold or rule did you use, and how many pairs did it flag?]

The agent's take:
- Agent's answer: [paste it]
- Do you agree? [yes/no, and why or why not]

## Part 7 — What we found on our own

[What did you look for? What (if anything) did you find? Do you think it's worth escalating? What's one additional check that would help you decide?]
