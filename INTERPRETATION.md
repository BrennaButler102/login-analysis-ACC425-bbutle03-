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
The threshold rule used was the straight line distance between consecutive logins from their coordinates and the hours between them and then what that speed implies. For example, a pair is flagged when it is more than 100 miles apart because that would need more than 60 mph which is about the fastest realistic driving speed because anything more needs a flight. 46 of the 47 flags come from MPiddlesden66 which switches between Illinois and California which is about 1,780 miles apart and is often a late night login in one state and an early login the next morning so the only option would be an overnight flight but that seems strange. 

The agent's take:
- Agent's answer:
**Rule:** Using only U.S. logins, I put each user's attempts in time order and measured every consecutive pair: straight-line (haversine) distance between the two latitude/longitude points, hours between them, and implied speed (miles ÷ hours). I expect a person's next login to be either close to the last one or far enough away in time that they could have driven there. A pair is flagged when it is **more than 100 miles apart AND would need more than 60 mph** to cover. Under 100 miles is within the error of IP-based location, and 60 mph is about the fastest realistic door-to-door driving speed, so anything faster would need a flight or wasn't the same person in the same place. I didn't use a "faster than a jet" (500 mph) rule because no pair in the data comes close: it would flag nothing.

**What the bot flagged:** **47 pairs, 0 on the same day.** 46 belong to **MPiddlesden66** (Marney Piddlesden) and 1 to **DGrose49**. For context, 97.84% of the 1,281,988 consecutive pairs are within 7 miles, and a user's location never changes within a day. Of the 952 pairs more than 100 miles apart, 873 stay within one state and are slow enough to drive, so they aren't flagged. Full list: `distance_flags.csv`; chart: `charts/distance_flags.png`.

**Three flagged pairs and my call on each:**
1. **MPiddlesden66, LogEntry 5324631 → 5324938:** Champaign, IL at 23:46 on 6/16 to Santa Barbara, CA at 07:53 on 6/17. That's 1,782 miles in 8.1 hours (219 mph), and the California attempt failed. **Investigate.** One overnight flight is possible, but this user makes the same Illinois↔California switch 67 times in seven months, often a late-night login in one state and a ~07:50 login in the other the next morning. Nobody flies red-eyes twice a week, so this looks like a shared login or two people using one account.
2. **MPiddlesden66, LogEntry 5300683 → 5301005:** Santa Barbara, CA at 23:10 on 6/13 to Champaign, IL at 07:49 on 6/14. That's 1,766 miles in 8.6 hours (204 mph). The Illinois login comes from 165.254.183.26, a shared company address used by 274 accounts. **Investigate.** A company network login 8.6 hours after a California home login means either someone else is at the office using these credentials, or she's connecting remotely in a way that makes her appear to be at the office. Check with the employee and IT which it is.
3. **DGrose49, LogEntry 6248846 → 6249170:** 11/15 at 23:50 to 11/16 at 07:57, 492 miles in 8.1 hours (60.6 mph), only just over the threshold, both labeled Kansas. **Explainable.** The second point is exactly 38, −97, a default placeholder point in central Kansas that location lookups use when they only know the country (20,814 logins in the log sit on it). The distance is a location-data artifact, not travel.
   
- Do you agree? Yes, I do agree with what is picked up because most logins are within the distance range which would make sense from someone logining into work. The ones that are flagged do not make sense unless an employee was taking an overnight flight. This could be the case if this employee has to fly back and forth for business but this should be looked into more. 


## Part 7 — What we found on our own

First I looked at the volume which was the main check. I examined the days with at least five times the person's own median and 50 plus attempts. The chat bot found that there was a 346 spike days across 106 people. It said that the biggest spike is 11.5 times someone's normal day, and the highest count is 295 attempts. Zero of them involve a never before seen IP address. The failure share on spike days is 19.3% which is the same as on all days. 
**Check:** every person's day against their own median day
**Escalate:** No, no spike day shows an attack sign as there is no new IP addresses and there no new failure share 
**Additional Check:** Match spike daya against actual work and see whether they cluster around month-end close

Second, I looked into the timing and there were zero logins before 5am and only 45 people have even one login well outside of their usual hours, and the most anyone has is five logins. 
**Check:** attempts and failure rate by hour, weekend versus weekday, and logins more than two hours outside each person's own usual window
**Escalate:** No, off-hours logins are rare, at most a handful per person. The only odd timing is the North Korea attack which is already in part five. 
**Additional Check:** Compare login hours with HR schedules and each person's time zone

Third, I went further into locations and all 9,721 non-US attempts belong to the two known attacks so there is not much more to look into based upon what is covered in part 5 already. This is not worth escalating but one additional check that could help me decide would be 
**Check:** countries, states, states per person, IP addresses per person, and the most shared IP addresses
**Escalate:** No, every employee attempt is in the US and the cross-country user is already in part six. 
**Additional Check:** Get IT's list of office and VPN IP ranges and flag logins from anything outside it, especially the 96 IP addresses used by only one person

Lastly, I looked into failures and successes and the longest failure run that ended in a success is 16. The attempts were about 20 seconds apart from the person's own IP address, so it looks like someone mistyping a password, not a script. 
**Check:** each run of failures that ends in a success, measuring its length, its speed, and whether the success came from the same IP address 
**Escalate:** Yes because there is a control gap. The failure runs look like a mistyped password, not fraud but common policies lock an account after three to ten failures in a row, and five accounts went past ten without being locked. The longest runs are EJeanneau51, Admin, and ABragger43. Lockout doesn't seem to be set or enforced which is what let both attacks kept trying. 
**Additional Check:** Compare long failure runs with help desk password reset tickets and confirm with IT what the lockout setting is 
