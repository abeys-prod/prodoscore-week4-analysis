import pandas as pd

BASE = "/Users/abeysaleh/Desktop/Prodoscore/Week-4/"

# ── LOAD ─────────────────────────────────────────────────────────────────────
unique = pd.read_csv(BASE + "prodoscore_crx_websites_unique.csv")
daily  = pd.read_csv(BASE + "prodoscore_crx_website_daily.csv")

# ── WHAT IS ONE ROW IN EACH FILE? ────────────────────────────────────────────
print("=" * 65)
print("WHAT IS ONE ROW?")
print("=" * 65)

print("""
prodoscore_crx_websites_unique.csv
  One row = one unique website visited by the entire org in May 2026.
  Columns: website, n_employees, n_active_days, total_duration, total_clicks
  188 rows — one entry per distinct site, org-wide totals.

prodoscore_crx_website_daily.csv
  One row = one (employee × day × website) combination.
  Columns: employee_id, date, website, duration, clicks, url_changes
  40,826 rows — if the same person visited Gmail on 10 days, that is 10 rows.
""")

# ── WHAT DOES THE BROWSER ACTUALLY CAPTURE? ──────────────────────────────────
print("\n" + "=" * 65)
print("WHAT THE BROWSER CAPTURES")
print("=" * 65)
print("""
The CRX extension runs inside Chrome and logs every website a person
visits: which site, how long the tab was active (duration), how many
times they clicked (clicks), and how many times the URL changed
(url_changes, a proxy for navigating within a site).

clicks = actual mouse click events, not scrolls. A scroll does not
register as a click, so total_clicks is a real engagement signal —
it means the person was actively interacting with the page, not
just reading or leaving a tab open in the background.

It captures PRESENCE — that someone was on a site — not what they
actually did there. You know a person was on salesforce.com for
20 minutes, but not whether they logged a call or read a dashboard.
""")

# ── DURATION CAVEAT ───────────────────────────────────────────────────────────
print("=" * 65)
print("DURATION CAVEAT")
print("=" * 65)

zero_unique = (unique["total_duration"] == 0).sum()
zero_daily  = (daily["duration"] == 0).sum()

print(f"""
Unique file:  {zero_unique} of {len(unique)} rows have total_duration = 0  ({zero_unique/len(unique):.0%})
Daily file:   {zero_daily} of {len(daily)} rows have duration = 0       ({zero_daily/len(daily):.0%})

Duration tracking is unreliable in this feed — 92% of daily rows recorded
zero, and in the unique file all 43 zero-duration rows also have zero clicks,
meaning the browser never registered any interaction at all.

Filter rule: discard any website with zero total_clicks.
  - A site with no clicks was never meaningfully used — it may have been a
    background ping, a redirect, or a tab that opened and immediately closed.
  - Clicks are mouse click events (not scrolls) and are the most reliable
    signal of actual engagement in this feed.
  - Duration is kept as a secondary signal for sites that pass the click
    filter, but is not used for ranking on its own.
""")

# ── FILTER FUNCTION ───────────────────────────────────────────────────────────
def filter_browser_unique(df):
    """
    Remove any website with zero total_clicks.

    No clicks = no meaningful interaction. Covers both zero-duration rows
    (all of which also have zero clicks) and any rows where duration was
    recorded but the person never actually clicked anything.

    Returns: (clean_df, excluded_df)
    """
    no_click_mask = df["total_clicks"] == 0
    excluded = df[no_click_mask].copy()
    clean    = df[~no_click_mask].copy()

    print(f"  Zero-click rows removed : {no_click_mask.sum()}  "
          f"({no_click_mask.sum()/len(df):.0%} of {len(df)} rows)")
    print(f"  Rows kept               : {len(clean)} / {len(df)}")
    return clean, excluded

print("=" * 65)
print("APPLYING FILTER  (zero clicks → discard)")
print("=" * 65)
clean, excluded = filter_browser_unique(unique)


# ── TOP SITES ─────────────────────────────────────────────────────────────────
print("\n" + "=" * 65)
print("TOP SITES BY NUMBER OF EMPLOYEES  (who uses it)")
print("=" * 65)
by_people = clean.sort_values("n_employees", ascending=False).head(15)
print(by_people[["website", "n_employees", "n_active_days", "total_clicks", "total_duration"]].to_string(index=False))

print("\n" + "=" * 65)
print("TOP SITES BY TOTAL CLICKS  (where people actually interact)")
print("=" * 65)
by_clicks = clean.sort_values("total_clicks", ascending=False).head(15)
print(by_clicks[["website", "total_clicks", "n_employees", "n_active_days", "total_duration"]].to_string(index=False))

print("\n" + "=" * 65)
print("TOP SITES BY TOTAL DURATION  (where people spend the most time)")
print("=" * 65)
by_duration = clean.sort_values("total_duration", ascending=False).head(15)
print(by_duration[["website", "total_duration", "n_employees", "n_active_days", "total_clicks"]].to_string(index=False))

