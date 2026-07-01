import pandas as pd

BASE = "/Users/abeysaleh/Desktop/Prodoscore/Week-4/"

# ── LOAD ─────────────────────────────────────────────────────────────────────
apps_unique = pd.read_csv(BASE + "prodoscore_we360_apps_unique.csv")
details     = pd.read_csv(BASE + "prodoscore_we360_details.csv")
stats       = pd.read_csv(BASE + "prodoscore_we360_stats.csv")

# ── WHAT IS ONE ROW IN EACH FILE? ────────────────────────────────────────────
print("=" * 65)
print("WHAT IS ONE ROW?")
print("=" * 65)
print("""
prodoscore_we360_apps_unique.csv
  One row = one unique desktop app or URL seen across the org in May 2026.
  Columns: app, app_type, n_employees, n_active_days, total_duration, total_mouse_clicks
  666 rows — org-wide totals, one entry per distinct app/URL string.

prodoscore_we360_details.csv
  One row = one individual app session (the most granular level).
  Columns: employee_id, date, app, start_time, end_time, flag
  start_time and end_time are minutes from midnight — subtract to get duration.
  A person switching between apps every few seconds = many rows per minute.

prodoscore_we360_stats.csv
  One row = one (employee × day × app) combination, sessions rolled up.
  Columns: employee_id, date, app, app_type, mouse_clicks, duration
  Same data as details but collapsed — all sessions for that app on that
  day are summed into one row.
""")

# ── FILTERS ──────────────────────────────────────────────────────────────────
print("=" * 65)
print("FILTERS")
print("=" * 65)

# details: flag = 0 only
flag_counts = details["flag"].value_counts()
before_det  = len(details)
details     = details[details["flag"] == 0].copy()
after_det   = len(details)

# stats: duration > 0 (drops WE360 placeholder rows for unused apps)
before_st = len(stats)
stats     = stats[stats["duration"] > 0].copy()
after_st  = len(stats)

# apps_unique: total_duration > 0 (same logic — never-active apps)
before_ap  = len(apps_unique)
apps_unique = apps_unique[apps_unique["total_duration"] > 0].copy()
after_ap   = len(apps_unique)

print(f"""
details  — flag = 0 only
  Removed : {before_det - after_det} rows (flag = 333, system-generated/invalid)
  Kept    : {after_det} / {before_det}

  Same rule as Week 2. Sub-minute sessions (start_time == end_time) are kept —
  these are real window flashes (tabbing through apps), not tracking failures.

stats  — duration > 0
  Removed : {before_st - after_st} rows
  Kept    : {after_st} / {before_st}

  The WE360 agent pre-populates a row for every (employee × day × app)
  combination it has ever seen, even on days that app was never opened.
  Those placeholder rows have duration = 0 and zero clicks — not missing
  data, just empty slots. Filtering duration > 0 removes them cleanly.
  Note: rows with duration > 0 but zero mouse_clicks are kept — keyboard-
  heavy apps (Terminal, Sublime Text) produce no mouse clicks but are real.

apps_unique  — total_duration > 0
  Removed : {before_ap - after_ap} rows
  Kept    : {after_ap} / {before_ap}

  Same logic as stats. An app with zero total_duration across all 5 employees
  for the entire month was never the active window — not worth analyzing.
  18 apps with duration > 0 but zero mouse_clicks are kept (same reasoning).

Note: the desktop feed covers only {details['employee_id'].nunique()} employees,
not the full org. Pick someone from this set for any per-person analysis.
""")

# ── START / END TIME NOTE ─────────────────────────────────────────────────────
print("=" * 65)
print("START / END TIME")
print("=" * 65)
print("""
start_time and end_time are minutes from midnight, not clock times.
  485 = 8:05 AM  (485 / 60 = 8h 5m)
  600 = 10:00 AM

To get session duration in minutes: end_time - start_time.
Do not read them as timestamps.
""")

# ── APP vs URL IN app_type ────────────────────────────────────────────────────
print("=" * 65)
print("APP vs URL  (the app_type column)")
print("=" * 65)
print(f"""
app_type counts in the unique file (after filter):
{apps_unique['app_type'].value_counts().to_string()}

app  — a native desktop application the WE360 agent recognized by process
       name. The string has no URL scheme: "slack", "finder", "claude",
       "adobe photoshop 2026". These only run on the desktop; the browser
       would never see them.

url  — a specific web URL the agent captured while the browser was active.
       Always starts with https://. Example: "https://www.prodoscore.com/"
       These overlap with what the CRX browser feed sees, but the desktop
       agent records the full URL including path, while CRX records the domain.

The same tool can appear in both types: Slack the native app shows up as
"slack" (app), and Slack in the browser would appear as a url. Similarly,
"claude" is the Claude desktop app, while the browser feed has "claude.ai".
app_type is a hint from the agent, not a hand-curated category.
""")

# ── TOP DESKTOP APPS ─────────────────────────────────────────────────────────
print("=" * 65)
print("TOP APPS BY TOTAL DURATION")
print("=" * 65)
top_duration = apps_unique.sort_values("total_duration", ascending=False).head(15)
print(top_duration[["app", "app_type", "n_employees", "n_active_days", "total_duration", "total_mouse_clicks"]].to_string(index=False))

print("\n" + "=" * 65)
print("TOP APPS BY TOTAL MOUSE CLICKS")
print("=" * 65)
top_clicks = apps_unique.sort_values("total_mouse_clicks", ascending=False).head(15)
print(top_clicks[["app", "app_type", "n_employees", "n_active_days", "total_duration", "total_mouse_clicks"]].to_string(index=False))

print("\n" + "=" * 65)
print("TOP NATIVE APPS ONLY  (app_type = app)")
print("=" * 65)
top_native = (apps_unique[apps_unique["app_type"] == "app"]
              .sort_values("total_duration", ascending=False)
              .head(15))
print(top_native[["app", "n_employees", "n_active_days", "total_duration", "total_mouse_clicks"]].to_string(index=False))

# ── DESKTOP vs BROWSER ────────────────────────────────────────────────────────
print("\n" + "=" * 65)
print("HOW THE DESKTOP PICTURE DIFFERS FROM THE BROWSER")
print("=" * 65)
print("""
The browser feed captures websites — everything goes through Chrome.
The desktop feed captures what is actually running on the machine,
including apps the browser never touches.

Key differences:

1. Native apps are invisible to the browser.
   Finder, Adobe Photoshop, Adobe Illustrator, InDesign, Sublime Text,
   Messages, Todoist — these show up only in the desktop feed. A person
   could spend half their day in Photoshop and the browser feed would
   show nothing.

2. The desktop feed has far fewer employees (5 vs ~35 in the browser).
   It is not a full-org view — conclusions here apply only to the people
   whose machines have the WE360 agent installed.

3. URLs appear in both feeds but look different.
   Browser feed: "prodoscore.atlassian.net" (domain only)
   Desktop feed: "https://prodoscore.atlassian.net/" (full URL with scheme)
   Same site, different string format — important to remember when
   trying to match or deduplicate across feeds.

4. Duration is more reliable in the desktop feed.
   The WE360 agent tracks active window time at the OS level, not via
   a browser tab timer. Far fewer zero-duration rows than in the CRX feed.
""")
