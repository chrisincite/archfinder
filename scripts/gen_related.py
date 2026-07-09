#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""建「作品↔理解頁」反查，把 related slug 陣列灌回 scripts/works_full.json。

architect 頁：frontmatter weaviate_filter 裡的引號詞（不分 contains／Like）→
              designer 欄含該詞的作品掛該 slug。
concept／method 頁：## compiled_from 區塊裡的 UUID → id 相符的作品掛該 slug。
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WIKI = Path.home() / "Documents" / "archwiki" / "wiki"


def parse_fm(text):
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    fm, cur = {}, None
    for line in m.group(1).splitlines():
        if re.match(r"^\s+-\s+", line) and cur is not None:
            fm.setdefault(cur, []).append(line.split("-", 1)[1].strip())
            continue
        kv = re.match(r"^([A-Za-z_]+):\s*(.*)$", line)
        if kv:
            k, v = kv.group(1), kv.group(2).strip()
            if v == "":
                fm[k] = []
                cur = k
            else:
                fm[k] = v.strip('"') if not (v.startswith("[") and v.endswith("]")) else v
                cur = None
    return fm


def main():
    publish = json.loads((ROOT / "scripts" / "publish.json").read_text(encoding="utf-8"))
    works = json.loads((ROOT / "scripts" / "works_full.json").read_text(encoding="utf-8"))
    by_id = {w["id"]: w for w in works}
    related = {w["id"]: set() for w in works}
    titles = {}

    for e in publish:
        titles[e["slug"]] = e.get("title", e["slug"])
        text = (WIKI / e["src"]).read_text(encoding="utf-8")

        if e["kind"] == "architect":
            m = re.search(r"^weaviate_filter:\s*(.*)$", text, re.M)
            if not m:
                continue
            terms = re.findall(r'"([^"]+)"', m.group(1))
            for w in works:
                d = w.get("designer", "")
                if any(t in d for t in terms):
                    related[w["id"]].add(e["slug"])
        else:
            for uid in re.findall(r"`([0-9a-f-]{36})`", text):
                if uid in by_id:
                    related[uid].add(e["slug"])

    # slug → title（給卡片 relatedTitles 顯示用；architect 用 entity 標題）
    fm_title = {}
    for e in publish:
        text = (WIKI / e["src"]).read_text(encoding="utf-8")
        fm = parse_fm(text)
        fm_title[e["slug"]] = fm.get("title", e["slug"])

    for w in works:
        slugs = sorted(related[w["id"]])
        w["related"] = slugs
        w["relatedTitles"] = [fm_title.get(s, s) for s in slugs]

    dest = ROOT / "scripts" / "works_full.json"
    dest.write_text(json.dumps(works, ensure_ascii=False), encoding="utf-8")
    n_with_related = sum(1 for w in works if w["related"])
    print(f"寫回 {dest}：{len(works)} 筆，{n_with_related} 筆掛有 related")


if __name__ == "__main__":
    main()
