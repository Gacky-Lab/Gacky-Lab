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
    lines = [f"## {day}", "", f"対象　{HOST}（日本時間）", ""]
    if not rows:
        lines.append("観測データなし。未計測と訪問ゼロは区別できません。")
    else:
        lines += [f"訪問 {sum(r[1] for r in rows):,} 件 ／ ページ表示 {sum(r[2] for r in rows):,} 件",
                  "", "| 国・地域 | 訪問 | ページ表示 | 訪問の構成比 |", "|---|---:|---:|:---|"]
        total = sum(r[1] for r in rows)
        for country, visits, views in sorted(rows,key=lambda r:(-r[1],-r[2],r[0])):
            share = visits / total if total else 0
            bar = "▰" * round(share * 10)
            lines.append(f"| {country} | {visits:,} | {views:,} | {bar} {share:.1%} |")
    return "\n".join(lines)+"\n"

def fetch(account, token, start, end):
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
    return groups

def main():
    account, token = os.getenv("CF_ACCOUNT_ID"), os.getenv("CF_ANALYTICS_TOKEN")
    if not account or not token:
        raise SystemExit("Set repository variable CF_ACCOUNT_ID and secret CF_ANALYTICS_TOKEN.")
    now = datetime.now(JST).replace(microsecond=0)
    midnight = datetime.combine(now.date(), time.min, JST)
    previous = midnight - timedelta(days=1)
    archive = OUT / f"{previous.date()}.md"
    today = report(f"今日のアクセス　{now:%Y-%m-%d} 00:00〜{now:%H:%M}",
                   fetch(account, token, midnight, now))
    if now.hour >= 1 and not archive.exists():
        daily = report(str(previous.date()), fetch(account, token, previous, midnight))
        archive.write_text(daily, encoding="utf-8")
        (OUT/"latest.md").write_text(daily, encoding="utf-8")
    page = OUT/"README.md"
    marker = "<!-- report-end -->"
    _, tail = page.read_text(encoding="utf-8").split(marker, 1)
    page.write_text("# FADERA の国別アクセス\n\n"+today+"\n"+marker+tail, encoding="utf-8")

if __name__ == "__main__":
    main()
