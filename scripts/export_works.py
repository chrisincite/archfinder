#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""從本機 Weaviate（localhost:8080）分頁匯出 ArchProject3 全量作品 metadata。

desc 用「category_meta＋location」組合（客觀 metadata，沒有就留空）——
已裁決不用 content 生成，見 handoffs/archfinder.md Phase 3。

輸出：scripts/works_full.json（title/designer/origin/category_meta/location）。
"""
import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GRAPHQL = "http://localhost:8080/v1/graphql"
PAGE = 500

QUERY = """
{{
  Get {{
    ArchProject3(limit: {limit}{after_arg}) {{
      title
      designer
      origin
      category_meta
      location
      _additional {{ id }}
    }}
  }}
}}
"""


def fetch_page(after):
    after_arg = f", after: {json.dumps(after)}" if after is not None else ""
    q = QUERY.format(limit=PAGE, after_arg=after_arg)
    req = urllib.request.Request(
        GRAPHQL, data=json.dumps({"query": q}).encode("utf-8"),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.load(resp)
    if "errors" in data:
        sys.exit(f"GraphQL 錯誤：{data['errors']}")
    return data["data"]["Get"]["ArchProject3"]


def main():
    works = []
    after = None
    while True:
        page = fetch_page(after)
        if not page:
            break
        works.extend(page)
        after = page[-1]["_additional"]["id"]
        print(f"  已取 {len(works)} 筆…", file=sys.stderr)
        if len(page) < PAGE:
            break

    out = []
    for w in works:
        desc = "・".join(x for x in [w.get("category_meta"), w.get("location")] if x)
        out.append({
            "id": w["_additional"]["id"],
            "title": w.get("title", ""),
            "designer": w.get("designer", ""),
            "origin": w.get("origin", ""),
            "desc": desc,
        })

    dest = ROOT / "scripts" / "works_full.json"
    dest.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    print(f"寫入 {dest}：{len(out)} 筆（應為 7,459）")


if __name__ == "__main__":
    main()
