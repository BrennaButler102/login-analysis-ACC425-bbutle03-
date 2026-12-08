Course = 425
NETID = "bbutle03"

import csv
import gzip
import math
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # render to file, no display needed
import matplotlib.pyplot as plt
import matplotlib.ticker

BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
LOGIN_LOG = DATA_DIR / "login_log.csv.gz"
EMPLOYEES = DATA_DIR / "employee_data.csv"
CHART_DIR = BASE_DIR / "charts"
FACTS_FILE = BASE_DIR / "FACTS.md"
EMPLOYEE_LOGINS_CSV = BASE_DIR / "employee_logins.csv"

# Fixed "today" for any staleness / "how long ago" question in this lab.
TODAY = date(2022, 12, 1)

WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


# ---------- loading ----------

def load_logins(path=LOGIN_LOG):
    """Read every row of the gzipped login log as a dict."""
    with gzip.open(path, mode="rt", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_employees(path=EMPLOYEES):
    """Read employee_data.csv as a list of dicts."""
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


DATE_FORMATS = ("%Y-%m-%d", "%m/%d/%Y", "%m/%d/%y", "%Y/%m/%d")


def parse_date(value):
    """Parse a date string; blank -> None (null). Raises on an unknown format."""
    value = (value or "").strip()
    if not value:
        return None
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            pass
    raise ValueError(f"Unrecognized date: {value!r}")


def norm_user(name):
    """Normalize a username so the two files match despite case/whitespace."""
    return (name or "").strip().lower()


# ---------- facts ----------

def total_attempts(logins):
    """a. Total login attempts (one row = one attempt)."""
    return len(logins)


def failure_pct(logins):
    """b. Percentage of all attempts that failed, rounded to 2 dp."""
    if not logins:
        return 0.0
    failures = sum(1 for r in logins if (r.get("LoginSuccess") or "").strip().lower() == "failure")
    return round(failures / len(logins) * 100, 2)


def attempts_by_weekday(logins):
    """c. Login attempts per day of week, in Monday..Sunday order."""
    counts = Counter(parse_date(r["Date"]).strftime("%A") for r in logins if parse_date(r["Date"]))
    return {day: counts.get(day, 0) for day in WEEKDAYS}


def weekday_chart(counts, out=CHART_DIR / "logins_by_weekday.png"):
    """Bar chart of login attempts by day of week. Returns the saved path."""
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    bars = ax.bar(list(counts), list(counts.values()), color="#4C72B0")
    ax.bar_label(bars, fmt="{:,.0f}", fontsize=8)
    ax.set_title("Login attempts by day of week")
    ax.set_xlabel("Day of week")
    ax.set_ylabel("Login attempts")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def avg_attempts_per_employee_active_day(logins, employees):
    """d. Average attempts per employee per day they were actually active.

    Only usernames that appear in employee_data.csv count as employees.
    An "active day" is a (employee, Date) pair with at least one attempt,
    so days an employee had no attempts are not in the denominator.
    Result = employee attempts / number of employee-active-days, rounded to 2 dp.
    """
    employee_ids = {norm_user(e["UserName"]) for e in employees}
    per_user_day = Counter(
        (norm_user(r["UserName"]), r["Date"].strip())
        for r in logins
        if norm_user(r["UserName"]) in employee_ids
    )
    if not per_user_day:
        return 0.0
    return round(sum(per_user_day.values()) / len(per_user_day), 2)


def employee_name(emp):
    """'First Last' from whichever parts exist; None (null) if both are missing."""
    parts = [(emp.get(k) or "").strip() for k in ("FirstName", "LastName")]
    name = " ".join(p for p in parts if p)
    return name or None


def employee_login_counts(logins, employees, out=EMPLOYEE_LOGINS_CSV):
    """Every employee with their successful / failed login counts.

    Join: employee_data LEFT JOIN login_log on UserName.
    - LEFT (employees on the left) so employees who never appear in the log
      are still listed; their counts are a true 0 (zero matching attempts).
    - Usernames in the log that are not employees are dropped, since the
      question is "for every employee".
    Missing name fields stay null (empty cell in the CSV), never filled in.
    Sorted by SuccessfulLogins descending, then UserName for stable ties.
    Returns the rows written.
    """
    success, failure = Counter(), Counter()
    for r in logins:
        user = norm_user(r["UserName"])
        result = (r.get("LoginSuccess") or "").strip().lower()
        if result == "success":
            success[user] += 1
        elif result == "failure":
            failure[user] += 1

    rows = []
    for emp in employees:
        user = norm_user(emp["UserName"])
        rows.append({
            "UserName": (emp.get("UserName") or "").strip() or None,
            "EmployeeName": employee_name(emp),
            "SuccessfulLogins": success.get(user, 0),
            "FailedLogins": failure.get(user, 0),
        })
    rows.sort(key=lambda row: (-row["SuccessfulLogins"], row["UserName"] or ""))

    with open(out, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["UserName", "EmployeeName", "SuccessfulLogins", "FailedLogins"])
        writer.writeheader()
        # csv writes None as an empty cell, so nulls stay null.
        writer.writerows(rows)
    return rows


def username_failure_rates(logins, employees, top=15):
    """Failure rate (failed / total attempts) for every username in the log.

    Join: login_log LEFT JOIN employee_data on UserName.
    - The log is the left side: every username with >= 1 attempt is kept,
      whether or not it is an employee.
    - Employees with no attempts are excluded (no attempts -> rate undefined,
      not 0%).
    - EmployeeName stays null (None) for usernames that aren't employees.
    Sorted by FailureRate desc, then TotalAttempts desc (a 100% rate over
    many attempts ranks above 100% over one), then UserName.
    Returns (top rows, number of distinct usernames).
    """
    emp_by_user = {norm_user(e["UserName"]): e for e in employees}
    total, failed = Counter(), Counter()
    spelling = {}  # normalized -> username as written in the log
    for r in logins:
        user = norm_user(r["UserName"])
        spelling.setdefault(user, r["UserName"].strip())
        total[user] += 1
        if (r.get("LoginSuccess") or "").strip().lower() == "failure":
            failed[user] += 1

    rows = []
    for user, n in total.items():
        emp = emp_by_user.get(user)
        rows.append({
            "UserName": emp["UserName"].strip() if emp else spelling[user],
            "IsEmployee": emp is not None,
            "EmployeeName": employee_name(emp) if emp else None,
            "FailedLogins": failed[user],
            "TotalAttempts": n,
            "FailureRate": round(failed[user] / n * 100, 2),  # n >= 1 by construction
        })
    rows.sort(key=lambda row: (-row["FailureRate"], -row["TotalAttempts"], row["UserName"]))
    return rows[:top], len(rows)


def failure_rate_chart(rows, out=CHART_DIR / "username_failure_rates.png"):
    """Horizontal bars of the top usernames' failure rates.

    Bar length = failure rate. Color = employee vs. not an employee.
    Each bar is labeled "failed / total" so a 100% rate built on hundreds of
    attempts stands apart from 100% on a single attempt.
    """
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    rows = list(reversed(rows))  # highest rate at the top of the chart
    colors = ["#C44E52" if not r["IsEmployee"] else "#4C72B0" for r in rows]
    fig, ax = plt.subplots(figsize=(9, max(3, 0.42 * len(rows) + 1.2)))
    bars = ax.barh([r["UserName"] for r in rows], [r["FailureRate"] for r in rows], color=colors)
    ax.bar_label(bars, labels=[f"{r['FailedLogins']:,} / {r['TotalAttempts']:,}" for r in rows],
                 padding=3, fontsize=8)
    ax.set_xlim(0, 115)
    ax.set_xlabel("Failure rate (%)  —  label = failed / total attempts")
    ax.set_title(f"Top {len(rows)} usernames by login failure rate")
    ax.spines[["top", "right"]].set_visible(False)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color="#C44E52", label="Not an employee"),
                       Patch(color="#4C72B0", label="Employee")],
              loc="lower right", frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def logins_after_termination(logins, employees):
    """Every login dated 1+ days after the employee's EndDate.

    Join: login_log INNER JOIN employee_data on UserName — only rows that are
    both a login and an employee with a non-null EndDate can qualify.
    Employees with a blank EndDate are skipped (null is not "before" anything).
    Sorted by LogEntry ascending.
    """
    emp_by_user = {norm_user(e["UserName"]): e for e in employees}
    rows = []
    for r in logins:
        emp = emp_by_user.get(norm_user(r["UserName"]))
        if emp is None:
            continue
        end, login_day = parse_date(emp.get("EndDate")), parse_date(r.get("Date"))
        if end is None or login_day is None:
            continue
        if (login_day - end).days >= 1:
            rows.append({
                "LogEntry": int(r["LogEntry"]),
                "EmployeeName": employee_name(emp),
                "EndDate": end.isoformat(),
                "LoginDate": login_day.isoformat(),
                "LoginSuccess": (r.get("LoginSuccess") or "").strip() or None,
            })
    rows.sort(key=lambda row: row["LogEntry"])
    return rows


def stale_active_employees(logins, employees, today=TODAY, min_days=30):
    """Current employees with >= 1 login whose last login is 30+ days before today.

    "Not terminated" = EndDate is null, or EndDate is after `today`
    (scheduled but not yet effective as of Dec 1, 2022).
    Join: employee_data INNER JOIN login_log — employees with no logins at
    all are excluded (no last login date to measure from; null, not 0).
    Last login = the latest Date of any attempt (success or failure).
    TimeToLogin = days from that date to `today`. Sorted descending.
    """
    last_seen = {}
    for r in logins:
        d = parse_date(r.get("Date"))
        if d is None:
            continue
        user = norm_user(r["UserName"])
        if user not in last_seen or d > last_seen[user]:
            last_seen[user] = d

    rows = []
    for emp in employees:
        end = parse_date(emp.get("EndDate"))
        if end is not None and end <= today:
            continue  # terminated
        last = last_seen.get(norm_user(emp["UserName"]))
        if last is None:
            continue  # never logged in
        days = (today - last).days
        if days >= min_days:
            rows.append({"UserName": emp["UserName"].strip(), "LastLoginDate": last.isoformat(),
                         "TimeToLogin": days})
    rows.sort(key=lambda row: (-row["TimeToLogin"], row["UserName"]))
    return rows


def non_employee_attempts(logins, employees):
    """Attempts whose UserName matches no employee (login_log ANTI-JOIN employee_data).

    Returns total, successes, failures, and failures by Country.
    A blank Country is kept as its own "(missing)" group, not dropped or merged.
    """
    employee_ids = {norm_user(e["UserName"]) for e in employees}
    unmatched = [r for r in logins if norm_user(r["UserName"]) not in employee_ids]
    result = Counter((r.get("LoginSuccess") or "").strip().lower() for r in unmatched)
    fail_by_country = Counter(
        (r.get("Country") or "").strip() or "(missing)"
        for r in unmatched
        if (r.get("LoginSuccess") or "").strip().lower() == "failure"
    )
    return {
        "total": len(unmatched),
        "success": result.get("success", 0),
        "failure": result.get("failure", 0),
        "failures_by_country": sorted(fail_by_country.items(), key=lambda kv: (-kv[1], kv[0])),
    }


MISSING_LOG_CSV = BASE_DIR / "missing_log_entries.csv"


def missing_log_entries(logins, out=MISSING_LOG_CSV):
    """Every LogEntry number absent between the lowest and highest ID.

    LogEntry should rise by exactly 1 per attempt, so any skipped number is a
    deleted record. Writes the full list (ascending) to missing_log_entries.csv.
    Returns (missing ids, gaps) where gaps are (first, last) runs of consecutive
    missing ids.
    """
    ids = sorted(int(r["LogEntry"]) for r in logins)
    present = set(ids)
    missing = [i for i in range(ids[0], ids[-1] + 1) if i not in present]

    gaps = []
    for m in missing:
        if gaps and m == gaps[-1][1] + 1:
            gaps[-1][1] = m
        else:
            gaps.append([m, m])

    with open(out, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["LogEntry"])
        writer.writerows([m] for m in missing)
    return missing, [tuple(g) for g in gaps]


def deletion_suspects(logins, missing, min_active_days=60, top=5):
    """Evidence for whose login records were deleted.

    The deleted rows are gone, but each one sat between surviving neighbors,
    and the log is in time order, so the previous surviving row gives the
    deleted row's date and hour. Three tests are compared against every
    "regular" user (active on >= min_active_days dates):
      1. Absence: which regular users have zero attempts on every gap date?
      2. Hour profile: cosine similarity between the hour-of-day pattern of
         the deleted rows and each user's own hour-of-day pattern.
      3. Volume: deleted rows per gap date vs. the user's attempts per active day.
    """
    by_id = {int(r["LogEntry"]): r for r in logins}

    def previous(m):
        j = m - 1
        while j not in by_id:
            j -= 1
        return by_id[j]

    est = [previous(m) for m in missing]
    missing_per_date = Counter(r["Date"] for r in est)
    missing_hours = Counter(int(r["LoginTime"][:2]) for r in est)
    gap_dates = set(missing_per_date)

    dates_by_user, hours_by_user, per_day = defaultdict(set), defaultdict(Counter), defaultdict(Counter)
    all_hours = Counter()
    for r in logins:
        u, h = r["UserName"].strip(), int(r["LoginTime"][:2])
        dates_by_user[u].add(r["Date"])
        hours_by_user[u][h] += 1
        per_day[u][r["Date"]] += 1
        all_hours[h] += 1

    def cosine(a, b):
        dot = sum(a[h] * b[h] for h in range(24))
        na = sum(a[h] ** 2 for h in range(24)) ** 0.5
        nb = sum(b[h] ** 2 for h in range(24)) ** 0.5
        return dot / (na * nb) if na and nb else 0.0

    regular = [u for u, ds in dates_by_user.items() if len(ds) >= min_active_days]
    absent_all = sorted(u for u in regular if not (dates_by_user[u] & gap_dates))
    similarity = sorted(((round(cosine(missing_hours, hours_by_user[u]), 3), u) for u in regular),
                        reverse=True)[:top]
    profile = {u: {"active_days": len(dates_by_user[u]),
                   "avg_per_active_day": round(sum(per_day[u].values()) / len(per_day[u]), 2),
                   "first_hour": min(hours_by_user[u]), "last_hour": max(hours_by_user[u])}
               for u in set(absent_all) | {u for _, u in similarity}}
    return {
        "missing_per_date": sorted(missing_per_date.items()),
        "missing_hours": [missing_hours.get(h, 0) for h in range(24)],
        "all_log_similarity": round(cosine(missing_hours, all_hours), 3),
        "regular_users": len(regular),
        "absent_all_gap_dates": absent_all,
        "hour_similarity_top": similarity,
        "profiles": profile,
    }


DISTANCE_CSV = BASE_DIR / "distance_flags.csv"
MIN_DISTANCE_MILES = 100   # below this, treat a move as IP-geolocation noise
MAX_GROUND_MPH = 60        # faster than this door-to-door, the trip needs a flight
EARTH_RADIUS_MILES = 3958.8


def haversine_miles(lat1, lon1, lat2, lon2):
    """Great-circle distance in miles between two latitude/longitude points."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_RADIUS_MILES * math.asin(math.sqrt(h))


def login_pairs_us(logins):
    """Every username's consecutive U.S. login attempts, with distance and time.

    Only rows with Country == United States and a latitude/longitude are used
    (a blank coordinate stays null and the row is skipped, not treated as 0).
    Each user's attempts are ordered by Date, LoginTime, then LogEntry.
    """
    by_user = defaultdict(list)
    for r in logins:
        if (r.get("Country") or "").strip() != "United States":
            continue
        lat, lon = (r.get("Latitude") or "").strip(), (r.get("Longitude") or "").strip()
        if not lat or not lon:
            continue
        by_user[r["UserName"].strip()].append(r)

    pairs = []
    for user in sorted(by_user):
        rows = sorted(by_user[user], key=lambda r: (r["Date"], r["LoginTime"], int(r["LogEntry"])))
        for a, b in zip(rows, rows[1:]):
            ta = datetime.fromisoformat(f"{a['Date'].strip()} {a['LoginTime'].strip()}")
            tb = datetime.fromisoformat(f"{b['Date'].strip()} {b['LoginTime'].strip()}")
            hours = (tb - ta).total_seconds() / 3600
            miles = haversine_miles(float(a["Latitude"]), float(a["Longitude"]),
                                    float(b["Latitude"]), float(b["Longitude"]))
            pairs.append((user, a, b, miles, hours))
    return pairs


def distance_flags(logins, employees, out=DISTANCE_CSV):
    """Flag consecutive U.S. logins that are too far apart for the time between them.

    Expectation: a person's next login is either near the last one, or far
    enough away in time that they could have driven there. A pair is flagged
    when BOTH hold:
      - distance > MIN_DISTANCE_MILES (100): smaller jumps are within the error
        of IP-based location, and
      - implied speed (distance / elapsed hours) > MAX_GROUND_MPH (60): the move
        couldn't be made by car door to door, so it needs a flight, or the two
        logins weren't made by the same person in the same place.
    Zero elapsed time with distance > 100 miles counts as infinite speed.
    Writes distance_flags.csv (fastest first) and returns (flags, all pairs, summary).
    """
    emp_by_user = {norm_user(e["UserName"]): e for e in employees}
    pairs = login_pairs_us(logins)
    flags = []
    for user, a, b, miles, hours in pairs:
        if miles <= MIN_DISTANCE_MILES:
            continue
        mph = miles / hours if hours > 0 else float("inf")
        if mph <= MAX_GROUND_MPH:
            continue
        emp = emp_by_user.get(norm_user(user))
        flags.append({
            "UserName": user,
            "EmployeeName": employee_name(emp) if emp else None,
            "PrevLogEntry": int(a["LogEntry"]), "PrevDate": a["Date"].strip(),
            "PrevTime": a["LoginTime"].strip(), "PrevState": a["State"].strip(),
            "PrevLat": a["Latitude"].strip(), "PrevLon": a["Longitude"].strip(),
            "PrevIP": a["IPAddress"].strip(), "PrevResult": a["LoginSuccess"].strip(),
            "NextLogEntry": int(b["LogEntry"]), "NextDate": b["Date"].strip(),
            "NextTime": b["LoginTime"].strip(), "NextState": b["State"].strip(),
            "NextLat": b["Latitude"].strip(), "NextLon": b["Longitude"].strip(),
            "NextIP": b["IPAddress"].strip(), "NextResult": b["LoginSuccess"].strip(),
            "DistanceMiles": round(miles, 1),
            "ElapsedHours": round(hours, 2),
            "ImpliedMPH": round(mph, 1) if mph != float("inf") else "inf",
            "SameDay": "Yes" if a["Date"].strip() == b["Date"].strip() else "No",
            "SameState": "Yes" if a["State"].strip() == b["State"].strip() else "No",
            "SameIP": "Yes" if a["IPAddress"].strip() == b["IPAddress"].strip() else "No",
        })
    flags.sort(key=lambda f: (-(f["ImpliedMPH"] if f["ImpliedMPH"] != "inf" else 1e18),
                              f["UserName"], f["PrevLogEntry"]))

    fields = list(flags[0]) if flags else ["UserName"]
    with open(out, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(flags)

    moved = [p for p in pairs if p[3] > MIN_DISTANCE_MILES]
    summary = {
        "pairs": len(pairs),
        "within_7mi_pct": round(sum(1 for p in pairs if p[3] <= 7) / len(pairs) * 100, 2) if pairs else None,
        "moved_over_min": len(moved),
        "moved_over_min_same_state": sum(1 for p in moved if p[1]["State"].strip() == p[2]["State"].strip()),
        "flagged": len(flags),
        "flagged_same_day": sum(1 for f in flags if f["SameDay"] == "Yes"),
        "flagged_by_user": sorted(Counter(f["UserName"] for f in flags).items(), key=lambda kv: (-kv[1], kv[0])),
        "over_500mph": sum(1 for p in moved if (p[4] <= 0 or p[3] / p[4] > 500)),
    }
    return flags, pairs, summary


def distance_chart(pairs, flags, out=CHART_DIR / "distance_flags.png"):
    """Elapsed time vs. distance for consecutive U.S. logins, flagged pairs in red.

    Both axes are log scale so a 2-mile and a 2,000-mile move are both
    visible. Gray = every pair that moved at all (context); red = flagged.
    The dashed line is 60 mph and the dotted line is 100 miles: flagged pairs
    are the ones above both, i.e. too far for the time between them.
    """
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    flagged_ids = {(f["PrevLogEntry"], f["NextLogEntry"]) for f in flags}
    moved = [(max(p[4], 1 / 60), p[3]) for p in pairs
             if p[3] > 0.5 and (int(p[1]["LogEntry"]), int(p[2]["LogEntry"])) not in flagged_ids]
    fig, ax = plt.subplots(figsize=(9, 5.5))
    ax.scatter([m[0] for m in moved], [m[1] for m in moved], s=4, color="#B0B7C3", alpha=0.5,
               linewidths=0, label=f"Other consecutive pairs that moved > 0.5 mi ({len(moved):,})")
    users = [u for u, _ in Counter(f["UserName"] for f in flags).most_common()]
    palette = ["#C44E52", "#DD8452", "#8172B3", "#937860"]
    for i, u in enumerate(users):
        fu = [f for f in flags if f["UserName"] == u]
        ax.scatter([max(f["ElapsedHours"], 1 / 60) for f in fu], [f["DistanceMiles"] for f in fu],
                   s=28, color=palette[i % len(palette)], edgecolors="black", linewidths=0.4,
                   label=f"Flagged: {u} ({len(fu)})", zorder=3)
    xs = [1 / 60, 400]
    ax.plot(xs, [x * MAX_GROUND_MPH for x in xs], "--", color="#333", linewidth=1,
            label=f"{MAX_GROUND_MPH} mph (fastest plausible by car)")
    ax.axhline(MIN_DISTANCE_MILES, linestyle=":", color="#333", linewidth=1,
               label=f"{MIN_DISTANCE_MILES} mi (below = location noise)")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(1 / 60, 400)
    ax.set_ylim(0.5, 4000)
    ax.set_xlabel("Hours since the user's previous login (log scale)")
    ax.set_ylabel("Miles from the previous login (log scale)")
    ax.set_title("Consecutive U.S. logins: distance vs. time between them")
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(
        lambda v, _: f"{v * 60:.0f} min" if v < 1 else f"{v:,.0f} h"))
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}" if v >= 1 else f"{v:g}"))
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    fig.tight_layout()
    fig.savefig(out, dpi=150, metadata={"Software": None})
    plt.close(fig)
    return out


SPIKE_MULTIPLE = 5     # a day is a spike at >= 5x the user's own median day
SPIKE_MIN_ATTEMPTS = 50
KNOWN_ATTACK_ACCOUNTS = {"admin", "ejeanneau51"}  # already explained in Parts 3 and 5


def own_baseline_checks(logins):
    """Part 7: compare each person to their own normal behavior.

    The two accounts already explained (Admin, EJeanneau51) are left out so
    they don't hide anything else. Main check (volume): for every user-day,
    attempts / that user's median attempts per active day. A day is a spike
    when it is >= SPIKE_MULTIPLE x the median AND >= SPIKE_MIN_ATTEMPTS. Each
    spike is then tested for attack signs: new IP addresses, unusual hours,
    or a failure share well above normal. Also reports three quick checks:
    logins before 05:00, non-US attempts, and the longest failure streak
    ending in a success.
    """
    rows = [r for r in logins if norm_user(r["UserName"]) not in KNOWN_ATTACK_ACCOUNTS]
    is_fail = lambda r: (r.get("LoginSuccess") or "").strip().lower() == "failure"
    per_day, day_rows, user_ips, user_hours = defaultdict(Counter), defaultdict(list), defaultdict(set), defaultdict(list)
    for r in rows:
        u, d = r["UserName"].strip(), r["Date"].strip()
        per_day[u][d] += 1
        day_rows[(u, d)].append(r)
        user_hours[u].append(int(r["LoginTime"][:2]))

    days, spikes = [], []
    for u in sorted(per_day):
        counts = per_day[u]
        med = sorted(counts.values())[len(counts) // 2] if len(counts) % 2 else \
            sum(sorted(counts.values())[len(counts) // 2 - 1: len(counts) // 2 + 1]) / 2
        hrs = sorted(user_hours[u])
        lo, hi = hrs[int(0.005 * len(hrs))], hrs[int(0.995 * len(hrs)) - 1]
        for d in sorted(counts):
            n = counts[d]
            days.append((u, d, med, n))
            if n >= SPIKE_MULTIPLE * med and n >= SPIKE_MIN_ATTEMPTS:
                today = day_rows[(u, d)]
                other_ips = {r["IPAddress"].strip() for dd in counts if dd != d for r in day_rows[(u, dd)]}
                spikes.append({
                    "UserName": u, "Date": d, "Attempts": n, "UsualMedian": round(float(med), 1),
                    "Multiple": round(n / med, 1),
                    "FailShare": round(sum(map(is_fail, today)) / n * 100, 1),
                    "NewIPs": len({r["IPAddress"].strip() for r in today} - other_ips),
                    "OutsideUsualHours": sum(1 for r in today if not lo <= int(r["LoginTime"][:2]) <= hi),
                })

    overall_fail = round(sum(map(is_fail, rows)) / len(rows) * 100, 1)
    spike_fail = round(sum(s["FailShare"] * s["Attempts"] for s in spikes) /
                       sum(s["Attempts"] for s in spikes), 1) if spikes else None

    by_user = defaultdict(list)
    for r in rows:
        by_user[r["UserName"].strip()].append(r)
    longest = (0, None, None)
    for u in sorted(by_user):
        run = 0
        for r in sorted(by_user[u], key=lambda r: int(r["LogEntry"])):
            if is_fail(r):
                run += 1
            else:
                if run > longest[0]:
                    longest = (run, u, r["Date"].strip())
                run = 0

    return {
        "days": days,
        "spikes": sorted(spikes, key=lambda s: (-s["Multiple"], s["UserName"], s["Date"])),
        "user_days": len(days),
        "spike_users": len({s["UserName"] for s in spikes}),
        "spikes_with_new_ip": sum(1 for s in spikes if s["NewIPs"]),
        "spikes_outside_hours": sum(1 for s in spikes if s["OutsideUsualHours"]),
        "spike_fail_share": spike_fail,
        "overall_fail_share": overall_fail,
        "before_5am": sum(1 for r in rows if int(r["LoginTime"][:2]) < 5),
        "non_us": sum(1 for r in rows if (r.get("Country") or "").strip() != "United States"),
        "longest_fail_streak": longest,
    }


def own_baseline_chart(result, out=CHART_DIR / "own_baseline_volume.png"):
    """Each user-day's attempts vs. that user's own median day.

    Gray = ordinary days, the cloud along the diagonal is "normal". Orange =
    spike days (>= 5x own median and >= 50 attempts). Dashed lines mark 1x
    and 5x the user's median, so a reader can see what spikes are measured
    against and that they sit at the edge of a continuous cloud rather than
    forming a separate cluster.
    """
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    spike_keys = {(s["UserName"], s["Date"]) for s in result["spikes"]}
    normal = [(m, n) for u, d, m, n in result["days"] if (u, d) not in spike_keys]
    spk = [(s["UsualMedian"], s["Attempts"]) for s in result["spikes"]]
    fig, ax = plt.subplots(figsize=(9, 5.5))
    ax.scatter([p[0] for p in normal], [p[1] for p in normal], s=4, color="#B0B7C3", alpha=0.35,
               linewidths=0, label=f"Ordinary user-days ({len(normal):,})")
    ax.scatter([p[0] for p in spk], [p[1] for p in spk], s=16, color="#DD8452", edgecolors="black",
               linewidths=0.3, label=f"Spike days: \u2265{SPIKE_MULTIPLE}\u00d7 own median and \u2265{SPIKE_MIN_ATTEMPTS} "
               f"attempts ({len(spk):,})", zorder=3)
    top = max([p[0] for p in normal + spk] + [1])
    xs = [0.5, top * 1.05]
    ax.plot(xs, xs, "-", color="#333", linewidth=0.8, label="1\u00d7 own median (a typical day)")
    ax.plot(xs, [x * SPIKE_MULTIPLE for x in xs], "--", color="#333", linewidth=1,
            label=f"{SPIKE_MULTIPLE}\u00d7 own median")
    ax.set_xlabel("User's own median attempts per active day")
    ax.set_ylabel("Attempts on that day")
    ax.set_title("Daily login volume compared with each person's own normal")
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    fig.tight_layout()
    fig.savefig(out, dpi=150, metadata={"Software": None})
    plt.close(fig)
    return out


HOLIDAY_CSV = BASE_DIR / "holiday_summary.csv"

# Company-closed holidays in 2022.
HOLIDAYS = [
    ("Memorial Day", date(2022, 5, 30)),
    ("Independence Day", date(2022, 7, 4)),
    ("Labor Day", date(2022, 9, 5)),
    ("Thanksgiving", date(2022, 11, 24)),
]
BASELINE_WEEKS = 4  # same weekday, this many weeks before and after


def holiday_summary(logins, out=HOLIDAY_CSV):
    """Holiday logins vs. what a normal working day would look like.

    Baseline ("expected if open") = average logins on the same weekday in the
    4 weeks before and the 4 weeks after the holiday. Only dates in the log
    are used (Thanksgiving has no weeks after it, since the log ends Nov 30)
    and other holidays are excluded. Average Sunday logins are added as a
    "closed day" reference. Attempts from outside the United States are
    split out so an attack on a closed day can't pass as staff activity.
    Writes holiday_summary.csv and returns its rows.
    """
    per_day, success_day, non_us_day = Counter(), Counter(), Counter()
    users_day = defaultdict(Counter)
    for r in logins:
        d = r["Date"].strip()
        per_day[d] += 1
        users_day[d][r["UserName"].strip()] += 1
        if (r.get("LoginSuccess") or "").strip().lower() == "success":
            success_day[d] += 1
        if (r.get("Country") or "").strip() != "United States":
            non_us_day[d] += 1

    holiday_dates = {h.isoformat() for _, h in HOLIDAYS}
    on_holiday = defaultdict(list)
    for r in logins:
        if r["Date"].strip() in holiday_dates:
            on_holiday[r["Date"].strip()].append(r)
    sundays = [n for d, n in per_day.items() if parse_date(d).weekday() == 6]
    sunday_avg = round(sum(sundays) / len(sundays), 2)

    rows = []
    for name, h in HOLIDAYS:
        key = h.isoformat()
        window = [(h + timedelta(weeks=k)).isoformat()
                  for k in range(-BASELINE_WEEKS, BASELINE_WEEKS + 1) if k]
        used = [d for d in window if d in per_day and d not in holiday_dates]
        baseline = round(sum(per_day[d] for d in used) / len(used), 2) if used else None
        actual = per_day.get(key, 0)
        top_user, top_n = (sorted(users_day[key].items(), key=lambda kv: (-kv[1], kv[0]))[0]
                           if users_day[key] else (None, 0))
        rows.append({
            "Holiday": name,
            "Date": key,
            "Weekday": h.strftime("%A"),
            "ActualLogins": actual,
            "SuccessfulLogins": success_day.get(key, 0),
            "FailedLogins": actual - success_day.get(key, 0),
            "NonUSAttempts": non_us_day.get(key, 0),
            "USLogins": actual - non_us_day.get(key, 0),
            "BaselineSameWeekdayAvg": baseline,
            "BaselineDaysUsed": len(used),
            "BaselineDates": " ".join(used),
            "PctOfBaseline": round(actual / baseline * 100, 2) if baseline else None,
            "USPctOfBaseline": round((actual - non_us_day.get(key, 0)) / baseline * 100, 2) if baseline else None,
            "SundayAvg": sunday_avg,
            "TopUser": top_user,
            "TopUserAttempts": top_n,
        })
        rows[-1].update(holiday_followup(rows[-1], on_holiday[key]))

    with open(out, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return rows


def holiday_followup(row, day_rows):
    """Follow-up columns: does the holiday match expectation, and if not, why.

    MatchesExpectation = "Yes" when the holiday had fewer logins than an
    average Sunday (a normal closed day), otherwise "No". The remaining
    columns describe the attempts from outside the US and the busiest user,
    and Finding / Investigate are written from those numbers, so they change
    whenever the data does.
    """
    is_ok = row["ActualLogins"] < row["SundayAvg"]
    is_fail = lambda r: (r.get("LoginSuccess") or "").strip().lower() == "failure"
    foreign = [r for r in day_rows if (r.get("Country") or "").strip() != "United States"]
    top = [r for r in day_rows if r["UserName"].strip() == row["TopUser"]]
    top_foreign = [r for r in top if (r.get("Country") or "").strip() != "United States"]
    top_success = [r for r in top if not is_fail(r)]
    countries = Counter((r.get("Country") or "").strip() or "(missing)" for r in foreign)
    top_country = sorted(countries.items(), key=lambda kv: (-kv[1], kv[0]))[0][0] if countries else None
    times = sorted(r["LoginTime"].strip() for r in foreign)
    foreign_success = sum(1 for r in foreign if not is_fail(r))

    out = {
        "MatchesExpectation": "Yes" if is_ok else "No",
        "NonUSTopCountry": top_country,
        "NonUSFailures": sum(1 for r in foreign if is_fail(r)),
        "NonUSSuccesses": foreign_success,
        "NonUSDistinctIPs": len({r["IPAddress"].strip() for r in foreign}),
        "NonUSFirstTime": times[0] if times else None,
        "NonUSLastTime": times[-1] if times else None,
        "TopUserNonUSAttempts": len(top_foreign),
        "TopUserSuccessfulLogins": len(top_success),
        "TopUserSuccessTimes": " ".join(sorted(r["LoginTime"].strip() for r in top_success)) or None,
        "TopUserSuccessCountries": " ".join(sorted({r["Country"].strip() for r in top_success})) or None,
    }
    if is_ok:
        out["Finding"] = (f"Matches expectation: {row['ActualLogins']:,} logins, "
                          f"{row['PctOfBaseline']:.2f}% of a normal {row['Weekday']} and below the "
                          f"average Sunday ({row['SundayAvg']:,.0f}).")
        out["Investigate"] = None
    else:
        share = len(top) / row["ActualLogins"] * 100
        out["Finding"] = (
            f"Does not match: {row['ActualLogins']:,} attempts ({row['PctOfBaseline']:.2f}% of a normal "
            f"{row['Weekday']}). {row['NonUSAttempts']:,} came from outside the US, mostly {top_country}, "
            f"from {out['NonUSDistinctIPs']:,} IPs between {out['NonUSFirstTime']} and {out['NonUSLastTime']}; "
            f"{out['NonUSFailures']:,} failed and {foreign_success:,} succeeded. {row['TopUser']} accounts for "
            f"{len(top):,} attempts ({share:.1f}% of the day). Excluding non-US attempts the day had "
            f"{row['USLogins']:,} logins ({row['USPctOfBaseline']:.2f}% of normal), in line with a closed day. "
            "Pattern fits an automated password-guessing attack on a day nobody was watching."
        )
        out["Investigate"] = (
            f"(1) Confirm no attempt succeeded: check authentication/VPN server logs and any lockouts or "
            f"password resets for {row['TopUser']} that day. (2) Why account lockout and alerting did not "
            f"stop {out['NonUSFailures']:,} failures. (3) Why {row['TopUser']} was targeted (leaked "
            f"credentials, phishing, privileged access). (4) Whether the same IPs or country tried other "
            "accounts elsewhere in the log."
        )
    return out


def holiday_chart(rows, out=CHART_DIR / "holiday_logins.png"):
    """One group per holiday: baseline vs. actual, side by side.

    The actual bar is split into US logins and attempts from outside the US,
    so a foreign attack on a closed day shows as its own color.
    """
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    x = list(range(len(rows)))
    w = 0.38
    base = [r["BaselineSameWeekdayAvg"] or 0 for r in rows]
    us = [r["USLogins"] for r in rows]
    foreign = [r["NonUSAttempts"] for r in rows]

    fig, ax = plt.subplots(figsize=(9, 5))
    b1 = ax.bar([i - w / 2 for i in x], base, w, color="#B0B7C3",
                label=f"Expected: same weekday avg (±{BASELINE_WEEKS} weeks)")
    b2 = ax.bar([i + w / 2 for i in x], us, w, color="#4C72B0", label="Actual: US logins")
    b3 = ax.bar([i + w / 2 for i in x], foreign, w, bottom=us, color="#C44E52",
                label="Actual: attempts from outside the US")
    ax.bar_label(b1, fmt="{:,.0f}", fontsize=8, padding=2)
    for i, r in enumerate(rows):
        ax.text(i + w / 2, r["ActualLogins"], f"{r['ActualLogins']:,}", ha="center",
                va="bottom", fontsize=8, fontweight="bold")
        if r["NonUSAttempts"]:
            ax.text(i + w / 2, r["USLogins"] + 250, f"US: {r['USLogins']:,}", ha="center",
                    va="bottom", fontsize=8, color="white", fontweight="bold")
    ax.axhline(rows[0]["SundayAvg"], color="#555", linestyle="--", linewidth=1)
    ax.text(len(rows) - 0.5, rows[0]["SundayAvg"], f"Avg Sunday: {rows[0]['SundayAvg']:,.0f}",
            ha="right", va="bottom", fontsize=8, color="#555")
    ax.set_xticks(x, [f"{r['Holiday']}\n{r['Date']} ({r['Weekday'][:3]})" for r in rows])
    ax.set_ylabel("Login attempts")
    ax.set_title("Holiday logins vs. a normal working day")
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, fontsize=8, loc="upper left", bbox_to_anchor=(0, -0.15), ncol=2)
    fig.tight_layout()
    fig.savefig(out, dpi=150, metadata={"Software": None})
    plt.close(fig)
    return out


def md_table(rows, columns):
    """Render a list of dicts as a markdown table; None shows as an empty cell."""
    lines = ["| " + " | ".join(columns) + " |", "|" + "---|" * len(columns)]
    for r in rows:
        lines.append("| " + " | ".join("" if r[c] is None else str(r[c]) for c in columns) + " |")
    return lines


# ---------- output ----------

def write_facts(login_path=LOGIN_LOG, employee_path=EMPLOYEES, out=FACTS_FILE):
    """Compute every fact and write FACTS.md (charts embedded inline)."""
    logins = load_logins(login_path)
    employees = load_employees(employee_path)

    total = total_attempts(logins)
    fail = failure_pct(logins)
    by_day = attempts_by_weekday(logins)
    chart = weekday_chart(by_day)
    avg_active = avg_attempts_per_employee_active_day(logins, employees)
    emp_rows = employee_login_counts(logins, employees)
    top_fail, n_usernames = username_failure_rates(logins, employees)
    fail_chart = failure_rate_chart(top_fail)
    after_end = logins_after_termination(logins, employees)
    stale = stale_active_employees(logins, employees)
    orphan = non_employee_attempts(logins, employees)
    missing, gaps = missing_log_entries(logins)
    suspects = deletion_suspects(logins, missing)
    gap_sizes = Counter(b - a + 1 for a, b in gaps)
    holidays = holiday_summary(logins)
    hol_chart = holiday_chart(holidays)
    dist_flags, dist_pairs, dist = distance_flags(logins, employees)
    dist_chart = distance_chart(dist_pairs, dist_flags)
    own = own_baseline_checks(logins)
    own_chart = own_baseline_chart(own)
    base = Path(out).parent

    chart_rel = chart.relative_to(Path(out).parent).as_posix()
    lines = [
        "# FACTS",
        "",
        f"- a. Total login attempts in the data set: {total:,}",
        f"- b. Percentage of all logins that failed: {fail:.2f}%",
        "- c. Total login attempts by day of week:",
        "",
        "| Day | Login attempts |",
        "|---|---:|",
        *[f"| {day} | {n:,} |" for day, n in by_day.items()],
        "",
        f"![Login attempts by day of week]({chart_rel})",
        "",
        f"- d. Average login attempts per employee per active day: {avg_active:.2f}",
        "",
        "## Employee login counts",
        "",
        f"- `employee_logins.csv` (employee_data LEFT JOIN login_log on UserName): {len(emp_rows):,} rows",
        "",
        "## Failure rate by username (top 15)",
        "",
        f"Every username with at least one attempt in the log ({n_usernames:,} distinct), "
        "employee or not (login_log LEFT JOIN employee_data on UserName). "
        "Failure rate = failed ÷ total attempts. "
        "Ties broken by total attempts (more first), then username.",
        "",
        "| Rank | UserName | Employee? | EmployeeName | Failed | Total | Failure rate |",
        "|---:|---|---|---|---:|---:|---:|",
        *[
            f"| {i} | {r['UserName']} | {'Yes' if r['IsEmployee'] else 'No'} | "
            f"{r['EmployeeName'] or ''} | {r['FailedLogins']:,} | {r['TotalAttempts']:,} | "
            f"{r['FailureRate']:.2f}% |"
            for i, r in enumerate(top_fail, 1)
        ],
        "",
        f"![Top usernames by login failure rate]({fail_chart.relative_to(base).as_posix()})",
        "",
        "## Logins after termination",
        "",
        "Logins dated 1+ days after the employee's EndDate "
        f"(login_log INNER JOIN employee_data; blank EndDate skipped): {len(after_end):,} logins",
        "",
        *(md_table(after_end, ["LogEntry", "EmployeeName", "EndDate", "LoginDate", "LoginSuccess"])
          if after_end else ["_None._"]),
        "",
        f"## Current employees with no login in {30}+ days (as of {TODAY.isoformat()})",
        "",
        "Not terminated (EndDate blank or after today), at least one login; "
        f"last login = latest attempt of any result: {len(stale):,} employees",
        "",
        *(md_table(stale, ["UserName", "LastLoginDate", "TimeToLogin"]) if stale else ["_None._"]),
        "",
        "## Login attempts with no matching employee",
        "",
        f"- Total attempts whose UserName is not in employee_data.csv: {orphan['total']:,}",
        f"- Succeeded: {orphan['success']:,}",
        f"- Failed: {orphan['failure']:,}",
        "",
        "Failures by country:",
        "",
        *(md_table([{"Country": c, "Failures": f"{n:,}"} for c, n in orphan["failures_by_country"]],
                   ["Country", "Failures"]) if orphan["failures_by_country"] else ["_None._"]),
        "",
        "## Missing LogEntry numbers",
        "",
        f"- Total missing LogEntry numbers: {len(missing):,} "
        f"(full list in `missing_log_entries.csv`)",
        f"- Separate gaps: {len(gaps):,} — "
        + ", ".join(f"{n:,} of {size} missing in a row" for size, n in sorted(gap_sizes.items())),
        "",
        "Missing records per date (date taken from the surviving record just before each gap):",
        "",
        *md_table([{"Date": d, "Missing": n} for d, n in suspects["missing_per_date"]], ["Date", "Missing"]),
        "",
        "## Whose records were deleted",
        "",
        f"Compared against the {suspects['regular_users']:,} regular users "
        "(active on 60+ dates). Each deleted record's date and hour come from the "
        "surviving record just before it, since the log is in time order.",
        "",
        "Regular users with zero attempts on every gap date: "
        + (", ".join(suspects["absent_all_gap_dates"]) or "_none_"),
        "",
        "Hour-of-day pattern of the deleted records:",
        "",
        "| Hour | " + " | ".join(f"{h:02d}" for h in range(24)) + " |",
        "|---|" + "---:|" * 24,
        "| Missing | " + " | ".join(str(n) for n in suspects["missing_hours"]) + " |",
        "",
        "Hour pattern alone doesn't single anyone out (many users share an 11–23 pattern); "
        "it narrows the field, and the absence test above picks one person from it.",
        "",
        "Closest match between the deleted records' hour pattern and each user's own "
        f"(cosine similarity, 1 = identical; whole log for comparison: {suspects['all_log_similarity']}):",
        "",
        *md_table([{"UserName": u, "Similarity": sim,
                    "Avg attempts / active day": suspects["profiles"][u]["avg_per_active_day"],
                    "Hours active": f"{suspects['profiles'][u]['first_hour']:02d}–"
                                    f"{suspects['profiles'][u]['last_hour']:02d}"}
                   for sim, u in suspects["hour_similarity_top"]],
                  ["UserName", "Similarity", "Avg attempts / active day", "Hours active"]),
        "",
        "## Holidays (company closed)",
        "",
        f"Expected = average logins on the same weekday in the {BASELINE_WEEKS} weeks before and "
        f"after each holiday (a normal working day; other holidays excluded; Thanksgiving uses "
        f"only the weeks before, since the log ends 2022-11-30). Closed-day reference: average "
        f"Sunday = {holidays[0]['SundayAvg']:,.2f} logins. Full detail in `holiday_summary.csv`.",
        "",
        *md_table([{**r,
                    "ActualLogins": f"{r['ActualLogins']:,}",
                    "NonUSAttempts": f"{r['NonUSAttempts']:,}",
                    "FailedLogins": f"{r['FailedLogins']:,}",
                    "BaselineSameWeekdayAvg": f"{r['BaselineSameWeekdayAvg']:,.2f}",
                    "PctOfBaseline": f"{r['PctOfBaseline']:.2f}%",
                    "USPctOfBaseline": f"{r['USPctOfBaseline']:.2f}%",
                    "TopUser": f"{r['TopUser']} ({r['TopUserAttempts']:,})"}
                   for r in holidays],
                  ["Holiday", "Date", "Weekday", "ActualLogins", "SuccessfulLogins", "FailedLogins",
                   "NonUSAttempts", "BaselineSameWeekdayAvg", "BaselineDaysUsed", "PctOfBaseline",
                   "USPctOfBaseline", "TopUser"]),
        "",
        f"![Holiday logins vs. a normal working day]({hol_chart.relative_to(base).as_posix()})",
        "",
        "Which holiday doesn't match (fewer logins than an average Sunday = matches):",
        "",
        *[line for r in holidays for line in
          ([f"- **{r['Holiday']}**: {r['Finding']}"]
           + ([f"  - Investigate: {r['Investigate']}"] if r["Investigate"] else []))],
        "",
        "## Travel distance between consecutive U.S. logins",
        "",
        "Only U.S. logins. Each user's attempts are put in time order and every consecutive pair "
        "is measured: great-circle (haversine) distance in miles between the two lat/long points, "
        "hours between them, and implied speed = miles ÷ hours.",
        "",
        f"**Expectation / threshold:** a pair is flagged when it is more than {MIN_DISTANCE_MILES} miles "
        f"apart (smaller jumps are within the error of IP-based location) **and** the implied speed is "
        f"over {MAX_GROUND_MPH} mph (too fast to drive door to door, so the trip would need a flight, "
        f"or the logins weren't made by the same person in the same place).",
        "",
        f"- Consecutive U.S. pairs measured: {dist['pairs']:,}",
        f"- Pairs within 7 miles of the previous login: {dist['within_7mi_pct']:.2f}%",
        f"- Pairs more than {MIN_DISTANCE_MILES} miles apart: {dist['moved_over_min']:,} "
        f"({dist['moved_over_min_same_state']:,} of them within the same state)",
        f"- Pairs requiring over 500 mph (faster than a jet): {dist['over_500mph']:,}",
        f"- **Pairs flagged: {dist['flagged']:,}** (full detail in `distance_flags.csv`)",
        f"- **Flagged pairs on the same day: {dist['flagged_same_day']:,}**",
        "",
        "Flagged pairs by user:",
        "",
        *md_table([{"UserName": u, "Flagged pairs": n} for u, n in dist["flagged_by_user"]],
                  ["UserName", "Flagged pairs"]),
        "",
        f"![Distance vs. time between consecutive U.S. logins]({dist_chart.relative_to(base).as_posix()})",
        "",
        "## Part 7: each person compared with their own normal",
        "",
        "Admin and EJeanneau51 are left out (already explained as attacks in Parts 3 and 5). "
        f"Spike day = at least {SPIKE_MULTIPLE}\u00d7 the user's own median attempts per active day "
        f"and at least {SPIKE_MIN_ATTEMPTS} attempts. Each spike is checked for attack signs: IP "
        "addresses the user never used on any other day, logins outside the user's usual hours "
        "(their 0.5th–99.5th percentile hour), and a failure share well above normal.",
        "",
        f"- User-days compared: {own['user_days']:,}",
        f"- Spike days: {len(own['spikes']):,} across {own['spike_users']:,} users",
        f"- Spike days with a never-before-seen IP: {own['spikes_with_new_ip']:,}",
        f"- Spike days with any login outside the user's usual hours: {own['spikes_outside_hours']:,}",
        f"- Failure share on spike days: {own['spike_fail_share']}% vs. {own['overall_fail_share']}% on all days",
        f"- Other checks: logins before 05:00: {own['before_5am']:,}; non-U.S. attempts: {own['non_us']:,}; "
        f"longest failure streak ending in a success: {own['longest_fail_streak'][0]} "
        f"({own['longest_fail_streak'][1]}, {own['longest_fail_streak'][2]})",
        "",
        "Top 10 spike days (highest multiple of the user's own median):",
        "",
        *md_table(own["spikes"][:10], ["UserName", "Date", "Attempts", "UsualMedian", "Multiple",
                                       "FailShare", "NewIPs", "OutsideUsualHours"]),
        "",
        f"![Daily login volume vs. each person's own normal]({own_chart.relative_to(base).as_posix()})",
        "",
    ]
    Path(out).write_text("\n".join(lines), encoding="utf-8")
    return {"total": total, "fail_pct": fail, "by_weekday": by_day, "avg_active": avg_active,
            "employee_logins_rows": len(emp_rows), "distinct_usernames": n_usernames,
            "top15_failure_rates": top_fail, "logins_after_termination": len(after_end),
            "stale_active_employees": len(stale), "non_employee_attempts": orphan["total"],
            "missing_log_entries": len(missing), "gaps": len(gaps),
            "absent_on_all_gap_dates": suspects["absent_all_gap_dates"],
            "closest_hour_match": suspects["hour_similarity_top"][:3],
            "holidays": {r["Holiday"]: (r["ActualLogins"], r["BaselineSameWeekdayAvg"]) for r in holidays},
            "distance_flagged": dist["flagged"], "distance_flagged_same_day": dist["flagged_same_day"],
            "distance_flagged_by_user": dist["flagged_by_user"],
            "own_baseline": {k: v for k, v in own.items() if k not in ("days", "spikes")}
            | {"spike_days": len(own["spikes"])}}


if __name__ == "__main__":
    facts = write_facts()
    for key, value in facts.items():
        if key == "top15_failure_rates":
            value = ", ".join(f"{r['UserName']} {r['FailureRate']}%" for r in value[:3]) + ", ..."
        print(f"{key}: {value}")
    print(f"Wrote {FACTS_FILE}")
