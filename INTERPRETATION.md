# Findings and Interpretation

**Course/NetID:** ACC425, bbutle03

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
I would expect there to be fewer logins on these holidays because people are taking the day off and not working or because the office is closed. The bot computed a chart that had a lot of logins on July 4th but they were not from the US. This is concerning and shows that hackers may be targeting this holiday because they know people are not at work. The other holidays had far fewer logins than they would on a normal day which is to be expected. 

The agent's take:
- Agent's answer: Memorial Day: Matches expectation: 164 logins, 1.99% of a normal Monday and below the average Sunday (717).
Independence Day: Does not match: 8,533 attempts (103.83% of a normal Monday). 8,444 came from outside the US, mostly North Korea, from 100 IPs between 04:11:00 and 06:31:43; 8,444 failed and 0 succeeded. EJeanneau51 accounts for 8,445 attempts (99.0% of the day). Excluding non-US attempts the day had 89 logins (1.08% of normal), in line with a closed day. Pattern fits an automated password-guessing attack on a day nobody was watching.
Investigate: (1) Confirm no attempt succeeded: check authentication/VPN server logs and any lockouts or password resets for EJeanneau51 that day. (2) Why account lockout and alerting did not stop 8,444 failures. (3) Why EJeanneau51 was targeted (leaked credentials, phishing, privileged access). (4) Whether the same IPs or country tried other accounts elsewhere in the log.
Labor Day: Matches expectation: 169 logins, 2.13% of a normal Monday and below the average Sunday (717).
Thanksgiving: Matches expectation: 180 logins, 2.13% of a normal Thursday and below the average Sunday (717).
- Do you agree? Yes I do agree with it because it states that July 4th is abnormal and doesn't match the other holidays. The other holidays had only a hundreded to two hundred logins which is about 2% of a normal day but July 4th had over 104% of a normal Monday. Most of the attempts were from one account not inside the US and it was faster than what a normal person can type so it seems to be a hacker. 

## Part 6 — Travel distance

Your threshold and what the bot flagged:

[What threshold or rule did you use, and how many pairs did it flag?]

The agent's take:
- Agent's answer: [paste it]
- Do you agree? [yes/no, and why or why not]

## Part 7 — What we found on our own

[What did you look for? What (if anything) did you find? Do you think it's worth escalating? What's one additional check that would help you decide?]
