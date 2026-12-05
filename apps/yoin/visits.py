"""Publish daily aggregate Web Analytics for the production hostname only."""
import json
import os
import re
from datetime import datetime, time, timedelta, timezone
from pathlib import Path
from urllib.request import Request, urlopen

HOST = "fadera.pages.dev"
JST = timezone(timedelta(hours=9))
OUT = Path(__file__).resolve().parents[2] / "docs/fadera/analytics"
QUERY = """
query($account: string!, $start: Time!, $end: Time!) {
  viewer { accounts(filter: {accountTag: $account}) {
    rumPageloadEventsAdaptiveGroups(limit: 512, filter: {
      datetime_geq: $start, datetime_lt: $end, requestHost: "fadera.pages.dev"
    }) { dimensions { countryName } sum { visits } count }
  } }
}
"""

def report(day, groups):
    rows = []
    for group in groups:
        country = group["dimensions"]["countryName"] or "Unknown"
        if not re.fullmatch(r"[A-Za-z0-9 -]{1,64}", country):
            raise ValueError("Unexpected country label")
        visits, views = group["sum"]["visits"], group["count"]
        if any(type(n) is not int or n < 0 for n in (visits, views)):
            raise ValueError("Invalid aggregate")
        rows.append((country, visits, views))
    lines = [f"# FADERA 訪問集計　{day}（日本時間）", "", f"対象　{HOST}", ""]
    if not rows:
        lines.append("観測データなし。未計測と訪問ゼロは区別できません。")
    else:
        lines += [f"訪問 {sum(r[1] for r in rows):,} 件 ／ ページ表示 {sum(r[2] for r in rows):,} 件",
                  "", "| 国・地域 | 訪問 | ページ表示 |", "|---|---:|---:|"]
        lines.extend(f"| {c} | {v:,} | {p:,} |" for c,v,p in sorted(rows,key=lambda r:(-r[1],-r[2],r[0])))
    return "\n".join(lines)+"\n"

def main():
    account, token = os.getenv("CF_ACCOUNT_ID"), os.getenv("CF_ANALYTICS_TOKEN")
    if not account or not token:
        raise SystemExit("Set repository variable CF_ACCOUNT_ID and secret CF_ANALYTICS_TOKEN.")
    end = datetime.combine(datetime.now(JST).date(), time.min, JST)
    start = end - timedelta(days=1)
    utc = lambda stamp: stamp.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    payload = {"query": QUERY, "variables": {"account":account,"start":utc(start),"end":utc(end)}}
    req = Request("https://api.cloudflare.com/client/v4/graphql",json.dumps(payload).encode(),
                  {"Authorization":"Bearer "+token,"Content-Type":"application/json"})
    with urlopen(req,timeout=45) as resp:
        result = json.load(resp)
    if result.get("errors"):
        raise SystemExit("Cloudflare query failed: "+str([e.get("message") for e in result["errors"]]))
    accounts = result["data"]["viewer"]["accounts"]
    if len(accounts)!=1:
        raise SystemExit("Cloudflare account unavailable")
    groups = accounts[0]["rumPageloadEventsAdaptiveGroups"]
    if not isinstance(groups,list) or len(groups)>=512:
        raise SystemExit("Incomplete response")
    day = str(start.date())
    body = report(day,groups)
    (OUT/(day+".md")).write_text(body,encoding="utf-8")
    (OUT/"latest.md").write_text(body,encoding="utf-8")

if __name__ == "__main__":
    main()
