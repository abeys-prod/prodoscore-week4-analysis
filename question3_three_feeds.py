import pandas as pd

BASE = "/Users/abeysaleh/Desktop/Prodoscore/Week-4/"

# ── LOAD ─────────────────────────────────────────────────────────────────────
emp   = pd.read_csv(BASE + "prodoscore_employees.csv")
api   = pd.read_csv(BASE + "prodoscore_stats.csv")
crx   = pd.read_csv(BASE + "prodoscore_crx_website_daily.csv")
we360 = pd.read_csv(BASE + "prodoscore_we360_stats.csv")

# ── FILTERS ───────────────────────────────────────────────────────────────────
# CRX daily:  discard if BOTH clicks == 0 AND duration == 0
crx = crx[~((crx["clicks"] == 0) & (crx["duration"] == 0))].copy()

# WE360 stats: duration > 0  (drops placeholder rows)
we360 = we360[we360["duration"] > 0].copy()

# ── EMPLOYEES IN DESKTOP FEED ─────────────────────────────────────────────────
DESKTOP_IDS = [41862, 154558, 260612, 275190, 295376]

print("=" * 65)
print("QUESTION 3 — THREE-FEED COMPARISON")
print("All 5 employees with WE360 data also appear in CRX and API feeds.")
print("=" * 65)

for eid in DESKTOP_IDS:

    # lookup
    row  = emp[emp["id"] == eid].iloc[0]
    name = row["fullname"]
    role = row["role_title"]
    dept = row["department_name"]

    print(f"\n{'=' * 65}")
    print(f"EMPLOYEE {eid} — {name}  |  {role}  |  {dept}")
    print("=" * 65)

    # ── API feed ──────────────────────────────────────────────────────────────
    api_emp  = api[api["employee_id"] == eid]
    api_top  = (api_emp.groupby("product_name")["score"]
                .sum()
                .sort_values(ascending=False)
                .head(10))
    n_api    = api_emp["product_name"].nunique()

    print(f"\n  API PRODUCTS  ({n_api} unique products)")
    print(f"  {'Product':<40} {'Total Score':>12}")
    print(f"  {'-'*40} {'-'*12}")
    for product, score in api_top.items():
        print(f"  {product:<40} {score:>12.0f}")

    # ── CRX feed ──────────────────────────────────────────────────────────────
    crx_emp  = crx[crx["employee_id"] == eid]
    crx_top  = (crx_emp.groupby("website")
                .agg(total_clicks=("clicks", "sum"),
                     total_duration=("duration", "sum"),
                     n_days=("date", "nunique"))
                .sort_values("total_clicks", ascending=False)
                .head(10))
    n_crx    = crx_emp["website"].nunique()

    print(f"\n  BROWSER / CRX  ({n_crx} unique sites visited)")
    print(f"  {'Website':<45} {'Clicks':>8} {'Days':>6}")
    print(f"  {'-'*45} {'-'*8} {'-'*6}")
    for site, r in crx_top.iterrows():
        print(f"  {site:<45} {r['total_clicks']:>8.0f} {r['n_days']:>6.0f}")

    # ── WE360 feed ────────────────────────────────────────────────────────────
    we_emp   = we360[we360["employee_id"] == eid]
    we_top   = (we_emp.groupby(["app", "app_type"])
                .agg(total_duration=("duration", "sum"),
                     total_clicks=("mouse_clicks", "sum"),
                     n_days=("date", "nunique"))
                .sort_values("total_duration", ascending=False)
                .head(10)
                .reset_index())
    n_we     = we_emp["app"].nunique()

    print(f"\n  DESKTOP / WE360  ({n_we} unique apps/URLs with activity)")
    print(f"  {'App':<45} {'Type':>5} {'Duration':>10} {'Days':>6}")
    print(f"  {'-'*45} {'-'*5} {'-'*10} {'-'*6}")
    for _, r in we_top.iterrows():
        print(f"  {r['app']:<45} {r['app_type']:>5} {r['total_duration']:>10.0f} {r['n_days']:>6.0f}")

    # ── WHAT EACH FEED CATCHES ────────────────────────────────────────────────
    # native apps in WE360 = things browser/API can never see
    native = (we_emp[we_emp["app_type"] == "app"]
              .groupby("app")["duration"].sum()
              .sort_values(ascending=False)
              .head(5))

    # CRX sites not covered by known API product slugs
    api_products_seen = set(api_emp["product_name"].unique())

    print(f"\n  WHAT EACH FEED UNIQUELY CATCHES")
    print(f"  API only  — what the person DID (messages sent, meetings attended,")
    print(f"              files edited). Quantified actions, not time on screen.")

    print(f"\n  CRX adds  — websites the API never touches:")
    crx_sites = list(crx_top.index[:5])
    for s in crx_sites:
        print(f"              {s}")

    print(f"\n  WE360 adds — native desktop apps invisible to browser + API:")
    if len(native) > 0:
        for app, dur in native.items():
            print(f"              {app}  ({dur} min)")
    else:
        print(f"              (no native app activity for this employee)")

print(f"\n{'=' * 65}")
print("DO BROWSER + DESKTOP PLAUSIBLY FILL THE MISSING 44%?")
print("=" * 65)
print("""
Week 2 found that API products covered roughly 56% of active time.
The remaining 44% was unaccounted for. Looking at the three feeds
side by side across all 5 employees, the picture becomes clearer:

What the API already captures:
  Google Meet, Calendar, Gmail, Slack (message counts), Salesforce,
  Google Drive, Jira, Gemini, LinkedIn, GitHub — these are the
  API-connected products. They tell you WHAT someone did but not
  necessarily how long they spent doing it.

What CRX adds:
  Websites with no API integration — specific internal URLs, customer
  agent portals, tools like Canva, YouTube Studio, Pardot, Gong,
  Teamwalnut, Monday.com. For employees like Juan Felix (Marketing),
  this is significant volume of activity the API never sees.

What WE360 adds:
  Native desktop apps — Adobe Photoshop, Illustrator, InDesign,
  Finder, Terminal, Sublime Text, Messages, Todoist, Acrobat,
  Microsoft Teams. For Juan Felix, the Adobe suite alone accounts
  for a large portion of his day that is completely invisible to
  both the API and the browser feed.

Verdict: yes, browser + desktop plausibly fill toward the 44%.
  The clearest example is Juan Felix — his WE360 shows he spends
  significant time in the Adobe suite, which neither the API nor
  CRX would ever capture. For sales and support roles (Jake, Karen,
  Jamie), the WE360 and CRX fill in time between CRM actions that
  the API scores but doesn't fully time-account for. Peter (Executive)
  shows heavy Claude and Slack desktop use — both invisible to the
  API except as broad DC categories.

Caveat: feeds overlap. Slack appears in API (message count), WE360
  (native app time), and potentially CRX (browser version). Google
  Meet appears in API (meeting minutes) and would appear in WE360
  as a URL. Adding all three feeds without deduplication would
  double-count. The 44% is a directional observation, not an exact
  sum — true coverage measurement would require deduplication first.
""")
