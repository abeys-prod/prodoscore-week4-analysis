import pandas as pd

BASE = "/Users/abeysaleh/Desktop/Prodoscore/Week-4/"
DESKTOP_IDS = [41862, 154558, 260612, 275190, 295376]

# ── CANONICAL NAME MAPPINGS ───────────────────────────────────────────────────
# The same tool appears under different names across feeds.
# Canonical names let us match them cross-feed for deduplication.
# Priority: WE360 > API > CRX
# Tools not in any map keep their raw name — no cross-feed conflict exists.

API_CANONICAL = {
    'slack_chats' : 'slack',
    'crx-linkedin': 'linkedin',
    'crx-slslft'  : 'salesloft',
    'crx-zoominfo': 'zoominfo',
    'crx-docusign': 'docusign',
    'gemini'      : 'gemini',
    'jr_bug'      : 'jira',   'jr_epic' : 'jira',
    'jr_othr'     : 'jira',   'jr_sbtsk': 'jira',
    'jr_story'    : 'jira',   'jr_tsk'  : 'jira',
    'sfints'      : 'salesforce', 'sf_account': 'salesforce',
    'sf_events'   : 'salesforce', 'sf_note'   : 'salesforce',
    'sfcalls'     : 'salesforce', 'sfleads_n' : 'salesforce',
    'salesforce_n': 'salesforce', 'ch_activts': 'salesforce',
    'gmail'       : 'gmail',
    'meets'       : 'google_meet',
    'calendar'    : 'google_calendar',
    'docs'        : 'google_drive',
    'hangouts'    : 'google_chat',
    'gh_cmt'      : 'github',  'gh_pull': 'github',
    # Too broad to map — excluded from deduplication, kept as-is
    'crx-arbitd'  : None,
    'we_b1'       : None,  'we_ba': None,
    'we_bu'       : None,  'we_os': None,
}

# WE360 url-type normalized domains → canonical
WE360_URL_CANONICAL = {
    'prodoscore.atlassian.net'      : 'jira',
    'prodoscore.lightning.force.com': 'salesforce',
    'www.linkedin.com'              : 'linkedin',
    'gemini.google.com'             : 'gemini',
    'app.salesloft.com'             : 'salesloft',
    'app.zoominfo.com'              : 'zoominfo',
}

# WE360 app-type names → canonical
WE360_APP_CANONICAL = {
    'slack': 'slack',
}

# CRX domains → canonical
CRX_CANONICAL = {
    'prodoscore.atlassian.net'      : 'jira',
    'prodoscore.lightning.force.com': 'salesforce',
    'www.linkedin.com'              : 'linkedin',
    'gemini.google.com'             : 'gemini',
    'app.salesloft.com'             : 'salesloft',
    'app.zoominfo.com'              : 'zoominfo',
}

# ── LOAD & FILTER ─────────────────────────────────────────────────────────────
crx   = pd.read_csv(BASE + "prodoscore_crx_website_daily.csv")
we360 = pd.read_csv(BASE + "prodoscore_we360_stats.csv")
api   = pd.read_csv(BASE + "prodoscore_stats.csv")
emp   = pd.read_csv(BASE + "prodoscore_employees.csv")

crx   = crx[~((crx["clicks"] == 0) & (crx["duration"] == 0))].copy()
we360 = we360[we360["duration"] > 0].copy()

crx   = crx[crx["employee_id"].isin(DESKTOP_IDS)].copy()
we360 = we360[we360["employee_id"].isin(DESKTOP_IDS)].copy()
api   = api[api["employee_id"].isin(DESKTOP_IDS)].copy()

# ── STEP 1: CRX ↔ WE360 URL DEDUPLICATION ────────────────────────────────────
# Normalize URLs for comparison: strip https://, trailing slash, lowercase

def normalize_url(url):
    url = str(url).strip().lower()
    for prefix in ["https://", "http://"]:
        if url.startswith(prefix):
            url = url[len(prefix):]
    return url.rstrip("/")

we360["normalized"] = we360["app"].apply(normalize_url)
crx["normalized"]   = crx["website"].apply(normalize_url)

we360_urls = we360[we360["app_type"] == "url"].copy()
we360_apps = we360[we360["app_type"] == "app"].copy()

# Lookup: (employee_id, date) → set of normalized WE360 url strings
we360_url_lookup = (
    we360_urls.groupby(["employee_id", "date"])["normalized"]
    .apply(set).to_dict()
)

# Lookup: (employee_id, date) → set of lowercased WE360 app names
we360_app_lookup = (
    we360_apps.groupby(["employee_id", "date"])["app"]
    .apply(lambda x: set(a.strip().lower() for a in x))
    .to_dict()
)

def fits_inside(app_name, crx_domain):
    """One string is fully contained within the other. Requires 4+ chars to
    avoid spurious matches on short strings like 'go' or 'ai'."""
    if min(len(app_name), len(crx_domain)) < 4:
        return False
    return app_name in crx_domain or crx_domain in app_name

def find_we360_match(employee_id, date, crx_domain, url_lookup, app_lookup):
    # First: check WE360 URL-type entries (normalized domain startswith)
    for candidate in url_lookup.get((employee_id, date), set()):
        if candidate.startswith(crx_domain):
            return candidate
    # Second: check WE360 app-type entries (bidirectional containment)
    for app_name in app_lookup.get((employee_id, date), set()):
        if fits_inside(app_name, crx_domain):
            return app_name
    return None

crx["we360_match"] = crx.apply(
    lambda r: find_we360_match(
        r["employee_id"], r["date"], r["normalized"],
        we360_url_lookup, we360_app_lookup
    ), axis=1
)

crx_matched = crx[crx["we360_match"].notna()].copy()
crx_only    = crx[crx["we360_match"].isna()].copy()

# ── STEP 2: BUILD INITIAL UNIFIED TABLE ──────────────────────────────────────
# Assign canonical names and source to each row

we360_url_out             = we360_urls[["employee_id","date","app","duration","mouse_clicks","normalized"]].copy()
we360_url_out["tool"]     = we360_url_out["app"]
we360_url_out["type"]     = "url"
we360_url_out["source"]   = "we360_url"
we360_url_out["clicks"]   = we360_url_out["mouse_clicks"]
we360_url_out["score"]    = 0.0
we360_url_out["canonical"]= we360_url_out["normalized"].map(WE360_URL_CANONICAL)

we360_app_out             = we360_apps[["employee_id","date","app","duration","mouse_clicks"]].copy()
we360_app_out["tool"]     = we360_app_out["app"]
we360_app_out["type"]     = "app"
we360_app_out["source"]   = "we360_app"
we360_app_out["clicks"]   = we360_app_out["mouse_clicks"]
we360_app_out["score"]    = 0.0
we360_app_out["canonical"]= we360_app_out["app"].map(WE360_APP_CANONICAL)

crx_only_out              = crx_only[["employee_id","date","website","duration","clicks"]].copy()
crx_only_out["tool"]      = crx_only_out["website"]
crx_only_out["type"]      = "url"
crx_only_out["source"]    = "crx_only"
crx_only_out["score"]     = 0.0
crx_only_out["canonical"] = crx_only_out["website"].map(CRX_CANONICAL)
crx_only_out              = crx_only_out.rename(columns={"duration": "duration"})

COLS = ["employee_id","date","tool","type","source","duration","clicks","score","canonical"]
unified = pd.concat([
    we360_url_out[COLS],
    we360_app_out[COLS],
    crx_only_out[COLS],
], ignore_index=True)

# ── STEP 3: API CANONICAL DEDUPLICATION ──────────────────────────────────────
# For each API product with a canonical name, check if it already exists in
# unified. If WE360 has it → drop API. If crx_only has it → replace with API.
# API rows with no unified match → add as api_only.

api["canonical"] = api["product_slug"].map(API_CANONICAL)
api_mapped = api[api["canonical"].notna()].copy()

# Aggregate multi-slug canonicals (e.g. all Salesforce slugs → one 'salesforce' row)
api_agg = (api_mapped
           .groupby(["employee_id", "date", "canonical"])
           .agg(score=("score", "sum"))
           .reset_index())
api_agg["tool"]     = api_agg["canonical"]
api_agg["type"]     = "api"
api_agg["source"]   = "api"
api_agg["duration"] = 0.0
api_agg["clicks"]   = 0.0

# Build lookup of (employee, date, canonical) → source in current unified
def get_unified_source(unified_df, eid, date, canonical):
    mask = (
        (unified_df["employee_id"] == eid) &
        (unified_df["date"] == date) &
        (unified_df["canonical"] == canonical)
    )
    rows = unified_df[mask]
    if len(rows) == 0:
        return None
    return rows.iloc[0]["source"]

rows_to_remove = []
rows_to_add    = []

for _, api_row in api_agg.iterrows():
    eid       = api_row["employee_id"]
    date      = api_row["date"]
    canonical = api_row["canonical"]

    existing_source = get_unified_source(unified, eid, date, canonical)

    if existing_source is None:
        # Tool not in unified → add as api_only
        rows_to_add.append(api_row[COLS].to_dict())

    elif "we360" in existing_source:
        # WE360 already has this tool → WE360 wins, drop API (do nothing)
        pass

    elif existing_source == "crx_only":
        # CRX has it but API > CRX → replace crx_only with api
        mask = (
            (unified["employee_id"] == eid) &
            (unified["date"] == date) &
            (unified["canonical"] == canonical)
        )
        rows_to_remove.extend(unified[mask].index.tolist())
        rows_to_add.append(api_row[COLS].to_dict())

if rows_to_remove:
    unified = unified.drop(index=rows_to_remove).reset_index(drop=True)

if rows_to_add:
    unified = pd.concat([unified, pd.DataFrame(rows_to_add)],
                        ignore_index=True)

# ── STEP 4: DISPLAY LABEL ─────────────────────────────────────────────────────
# Use canonical name for display when available, else raw tool name
unified["display"] = unified.apply(
    lambda r: r["canonical"] if pd.notna(r["canonical"]) else r["tool"], axis=1
)

# ── RESULTS ───────────────────────────────────────────────────────────────────
print("=" * 65)
print("THREE-FEED DEDUPLICATION SUMMARY")
print("=" * 65)

crx_orig    = len(crx_matched) + len(crx_only)
we360_total = len(we360_urls)  + len(we360_apps)
api_total   = len(api_agg)

print(f"""
Priority: WE360 > API > CRX

Step 1 — CRX ↔ WE360 URL deduplication (URL normalization):
  CRX rows examined   : {crx_orig}
  Matched to WE360    : {len(crx_matched)}  (dropped — WE360 is authoritative)
  CRX kept as-is      : {len(crx_only)}  (no WE360 equivalent on that day)

Step 2 — API canonical deduplication:
  API product-day rows: {api_total}  (after grouping multi-slug canonicals)
  WE360 already has it: API row dropped (WE360 wins)
  CRX only has it     : CRX row replaced by API
  New (API only)      : added as api source

Unified table rows    : {len(unified)}
  we360_url           : {(unified['source']=='we360_url').sum()}
  we360_app           : {(unified['source']=='we360_app').sum()}
  api                 : {(unified['source']=='api').sum()}
  crx_only            : {(unified['source']=='crx_only').sum()}
""")

# ── PER-EMPLOYEE TOP 5 ────────────────────────────────────────────────────────
print("=" * 65)
print("PER-EMPLOYEE TOP 5  (aggregated across May 2026)")
print("=" * 65)
print("""
Duration = WE360 minutes (reliable); 0 for API/CRX-sourced tools.
Clicks   = WE360 mouse clicks or CRX clicks; 0 for API-sourced tools.
Score    = Prodoscore score units (API only, different scale to duration).
""")

for eid in DESKTOP_IDS:
    row  = emp[emp["id"] == eid].iloc[0]
    name = row["fullname"]
    role = row["role_title"]

    emp_data = unified[unified["employee_id"] == eid].copy()

    # Aggregate across all days by display name
    agg = (emp_data.groupby(["display", "source"])
           .agg(total_duration=("duration", "sum"),
                total_clicks=("clicks",   "sum"),
                total_score=("score",     "sum"),
                n_days=("date", "nunique"))
           .reset_index()
           .sort_values("total_duration", ascending=False))

    top_duration = agg[agg["total_duration"] > 0].head(5)
    top_clicks   = agg[agg["total_clicks"]   > 0].sort_values(
        "total_clicks", ascending=False).head(5)
    top_score    = agg[agg["source"] == "api"].sort_values(
        "total_score", ascending=False).head(5)

    print(f"\n  {name}  |  {role}")
    print(f"  {'-'*60}")

    print(f"  Top 5 by Duration  (WE360 minutes):")
    if len(top_duration):
        for _, r in top_duration.iterrows():
            print(f"    {r['display']:<35} {r['total_duration']:>8.0f} min  "
                  f"({r['source']}, {r['n_days']} days)")
    else:
        print("    No WE360 duration data")

    print(f"\n  Top 5 by Clicks:")
    if len(top_clicks):
        for _, r in top_clicks.iterrows():
            print(f"    {r['display']:<35} {r['total_clicks']:>8.0f} clicks  "
                  f"({r['source']}, {r['n_days']} days)")
    else:
        print("    No click data")

    print(f"\n  Top 5 API tools by Score  (actions, not time):")
    if len(top_score):
        for _, r in top_score.iterrows():
            print(f"    {r['display']:<35} {r['total_score']:>8.0f} score  "
                  f"({r['n_days']} days)")
    else:
        print("    No API-only tools")

# Save unified
unified.to_csv(BASE + "unified_activity.csv", index=False)
print(f"\n{'='*65}")
print(f"Unified table saved → unified_activity.csv  ({len(unified)} rows)")
