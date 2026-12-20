"""Save daily page-view counts from Cloudflare Web Analytics, and summarise them per guide.

Cloudflare keeps full-detail Web Analytics data for about 7 days, then keeps a
sampled version for about six months. This script copies recent days into CSV
files that we own, so the history survives. Nothing is shown on the site yet.

Run daily by .github/workflows/stats.yml, which stores the output on the `stats`
branch. Environment:
  CLOUDFLARE_API_TOKEN   API token with Account > Account Analytics > Read
  CLOUDFLARE_ACCOUNT_ID  Cloudflare account ID
  CLOUDFLARE_SITE_TAG    optional: the Web Analytics site tag; without it the
                         query filters by host name instead
  SITE_HOST              host name to count (default healthdataguides.com)

Only aggregates are stored: pages, the site a reader came from, and counts per
day. For readers who came from another site, only that site's host name is kept,
never the path, which can carry personal details.

Usage:
  python3 scripts/stats/snapshot.py --out stats-data            # last 3 complete days
  python3 scripts/stats/snapshot.py --out stats-data --days 7
  python3 scripts/stats/snapshot.py --out stats-data --fixture rows.json   # offline test
"""
import argparse, csv, datetime as dt, json, os, pathlib, sys, urllib.request

GUIDES = ["fhir", "cql", "dhis2", "smart", "terminology", "analytics"]
# When to consider showing counts on the site, using visits since counting began:
# at least SHOW_MIN_GUIDES guides with SHOW_MIN_VISITS or more, and every other
# guide with SHOW_FLOOR_VISITS or more. Nothing reads this flag yet.
SHOW_MIN_GUIDES = 4
SHOW_MIN_VISITS = 1000
SHOW_FLOOR_VISITS = 500

API = "https://api.cloudflare.com/client/v4/graphql"
# The filter is written into the query text (values JSON-escaped), so the script
# does not depend on the API's internal input type names.
QUERY = """
{
  viewer {
    accounts(filter: { accountTag: %s }) {
      rumPageloadEventsAdaptiveGroups(filter: { %s }, limit: 10000) {
        count
        dimensions { date requestPath refererHost refererPath }
      }
    }
  }
}
"""
FIELDS = ["date", "path", "referrer_host", "referrer_path", "pageviews"]


def fetch_day(day, token, account, site_tag, host):
    flt = {"date": day.isoformat()}
    if site_tag:
        flt["siteTag"] = site_tag
    else:
        flt["requestHost"] = host
    literal = ", ".join(f"{k}: {json.dumps(v)}" for k, v in flt.items())
    body = json.dumps({"query": QUERY % (json.dumps(account), literal)}).encode()
    req = urllib.request.Request(API, data=body, headers={
        "Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        out = json.load(r)
    if out.get("errors"):
        sys.exit(f"Cloudflare API error for {day}: {json.dumps(out['errors'])}")
    accounts = out["data"]["viewer"]["accounts"]
    return accounts[0]["rumPageloadEventsAdaptiveGroups"] if accounts else []


def norm_path(p):
    p = (p or "/").split("?")[0].split("#")[0]
    if not p.startswith("/"):
        p = "/" + p
    if not p.endswith("/") and "." not in p.rsplit("/", 1)[-1]:
        p += "/"
    return p


def to_rows(groups, host):
    rows = {}
    for g in groups:
        d = g["dimensions"]
        ref_host = (d.get("refererHost") or "").lower()
        internal = ref_host == host
        key = (d["date"], norm_path(d.get("requestPath")),
               ref_host, norm_path(d.get("refererPath")) if internal else "")
        rows[key] = rows.get(key, 0) + int(g["count"])
    return [dict(zip(FIELDS, (*k, v))) for k, v in rows.items()]


def guide_of(path):
    first = path.strip("/").split("/")[0]
    return first if first in GUIDES else None


def summarise(rows, host, today):
    """Page views per guide, and visits: page views that entered the guide from
    outside it (another site, no referrer, or another part of this site)."""
    since30 = (today - dt.timedelta(days=30)).isoformat()
    per = {g: {"pageviews": 0, "visits": 0, "pageviews_30d": 0, "visits_30d": 0} for g in GUIDES}
    site = {"pageviews": 0, "visits": 0}
    for r in rows:
        n = int(r["pageviews"])
        external = r["referrer_host"] != host
        site["pageviews"] += n
        site["visits"] += n if external else 0
        g = guide_of(r["path"])
        if not g:
            continue
        entered = external or guide_of(r["referrer_path"]) != g
        recent = r["date"] >= since30
        per[g]["pageviews"] += n
        per[g]["visits"] += n if entered else 0
        if recent:
            per[g]["pageviews_30d"] += n
            per[g]["visits_30d"] += n if entered else 0
    dates = sorted({r["date"] for r in rows})
    over = [g for g in GUIDES if per[g]["visits"] >= SHOW_MIN_VISITS]
    under_floor = [g for g in GUIDES if per[g]["visits"] < SHOW_FLOOR_VISITS]
    return {
        "generated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "first_day": dates[0] if dates else None,
        "last_day": dates[-1] if dates else None,
        "site": site,
        "guides": per,
        "show_rule": (f"at least {SHOW_MIN_GUIDES} guides with {SHOW_MIN_VISITS}+ visits and every guide "
                      f"with {SHOW_FLOOR_VISITS}+, counted since counting began"),
        "guides_over_threshold": over,
        "guides_under_floor": under_floor,
        "ready_to_show": len(over) >= SHOW_MIN_GUIDES and not under_floor,
        "notes": "Counts come from Cloudflare Web Analytics: cookieless, sampled for older data, "
                 "and blocked by some content blockers, so treat them as a floor.",
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True, help="folder for pageviews.csv and summary.json")
    ap.add_argument("--days", type=int, default=3, help="complete days to fetch, ending yesterday (UTC)")
    ap.add_argument("--fixture", help="read Cloudflare groups from a JSON file instead of the API")
    a = ap.parse_args()
    host = os.environ.get("SITE_HOST", "healthdataguides.com").lower()
    today = dt.datetime.now(dt.timezone.utc).date()
    days = [today - dt.timedelta(days=i) for i in range(a.days, 0, -1)]

    if a.fixture:
        new = to_rows(json.loads(pathlib.Path(a.fixture).read_text()), host)
    else:
        token, account = os.environ.get("CLOUDFLARE_API_TOKEN"), os.environ.get("CLOUDFLARE_ACCOUNT_ID")
        if not token or not account:
            sys.exit("Set CLOUDFLARE_API_TOKEN and CLOUDFLARE_ACCOUNT_ID.")
        new = []
        for d in days:
            groups = fetch_day(d, token, account, os.environ.get("CLOUDFLARE_SITE_TAG"), host)
            if len(groups) >= 10000:
                sys.exit(f"{d}: hit the 10,000-row limit; split the query further.")
            new += to_rows(groups, host)
            print(f"{d}: {sum(g['count'] for g in groups)} page views")

    out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
    csv_path = out / "pageviews.csv"
    old = list(csv.DictReader(csv_path.open())) if csv_path.exists() else []
    fetched = {r["date"] for r in new}
    rows = [r for r in old if r["date"] not in fetched] + new  # re-fetched days replace old copies
    rows.sort(key=lambda r: (r["date"], r["path"], r["referrer_host"], r["referrer_path"]))
    with csv_path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS); w.writeheader(); w.writerows(rows)
    summary = summarise(rows, host, today)
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({g: v["visits"] for g, v in summary["guides"].items()}), "ready_to_show:", summary["ready_to_show"])


if __name__ == "__main__":
    main()
