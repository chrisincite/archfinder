#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""archfinder 建站腳本。

讀 archwiki 的 wiki 理解頁 md → 剝除非公開區塊（🧑 人類策展、compiled_from、/works/ 連結）
→ 轉 HTML 詳細頁 → 連同作品 metadata 卡注入 index.html 的 DATA 區塊。

用法：python3 scripts/build.py [--works-limit N]
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WIKI = Path.home() / "Documents" / "archwiki" / "wiki"

# ---- 發佈清單：scripts/publish.json（由 gen_slugs.py 產生，新增詞條＝重跑該腳本）----
PUBLISH = json.loads((ROOT / "scripts" / "publish.json").read_text(encoding="utf-8"))

KIND_LABEL = {"architect": "建築師", "concept": "空間概念", "method": "構法・材料",
              "region": "地域", "type": "類型", "work": "作品"}
MAG_OF = {"新建築": "sk", "住宅特集": "jt", "商店建築": "st"}


def parse_frontmatter(text):
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    if not m:
        sys.exit("frontmatter 缺失")
    fm, body = {}, m.group(2)
    cur_list = None
    for line in m.group(1).splitlines():
        if re.match(r"^\s+-\s+", line) and cur_list is not None:
            fm[cur_list].append(line.split("-", 1)[1].strip())
            continue
        kv = re.match(r"^([A-Za-z_]+):\s*(.*)$", line)
        if kv:
            k, v = kv.group(1), kv.group(2).strip()
            if v == "":
                fm[k] = []
                cur_list = k
            else:
                if v.startswith("[") and v.endswith("]"):
                    fm[k] = [x.strip() for x in v[1:-1].split(",")]
                else:
                    fm[k] = v.strip('"')
                cur_list = None
    return fm, body


def strip_private_sections(body):
    """剝除 🧑 人類策展與 compiled_from 區塊（可公開性 HARD GATE）。"""
    out, skip = [], False
    for line in body.splitlines():
        if line.startswith("## "):
            skip = ("🧑" in line) or ("compiled_from" in line)
        if not skip:
            out.append(line)
        # 保險：頁尾若還有其他內部區塊格式，於此擴充
    return strip_inline_human_markers("\n".join(out))


# 公開章節內文常見的「留待 🧑 核實」類註記詞（依長度排序，長的優先比對）
_HUMAN_MARKER_WORDS = "查證|核實|留待|詳見|待驗收|待查|確認|區|見|補|查"


def strip_inline_human_markers(text):
    """剝除公開章節內文裡殘留的 🧑 人類策展註記（HARD GATE：不可外洩 🧑 標記）。"""
    text = re.sub(r"（[^（）]*🧑[^（）]*）", "", text)
    text = re.sub(r"\([^()]*🧑[^()]*\)", "", text)
    text = re.sub(rf"(?:{_HUMAN_MARKER_WORDS})?\s*🧑\s*(?:{_HUMAN_MARKER_WORDS})?", "", text)
    # 公開章節內文偶有殘留的內部管線用語（weaviate/wiki_stale.py 等）：整句剝除
    text = re.sub(r"[^。！？]*(?:weaviate|wiki_stale\.py)[^。！？]*[。！？]?", "", text, flags=re.I)
    text = re.sub(r"[ 　]{2,}", " ", text)
    return text


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def inline(s, pub_slugs):
    """行內 markdown → HTML（含 wikilink 與可公開性連結處理）。"""
    s = esc(s)
    # 圖片引用一律剝除（可公開性 HARD GATE：誌面掃描圖不上站）
    s = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", s)
    # markdown 鏡像連結 ([名](../path/名.md)) → 整段剝除（由 wikilink 決定去留）
    s = re.sub(r"\s*\(\[.+?\]\(\.\.?/[^)]*\.md\)\)", "", s)
    # /works/ 連結 → 純文字（作品頁不公開；標籤可能含巢狀方括號，故用非貪婪 .+?）
    s = re.sub(r"\[(.+?)\]\(/works/[^)]*\)", r"\1", s)
    # 其餘指向 .md 的相對連結 → 純文字
    s = re.sub(r"\[(.+?)\]\(\.\.?/[^)]*\.md\)", r"\1", s)
    # wikilink：已發佈 → 連結；未發佈 → 虛線 span（詞條籌備中）
    def wl(m):
        target = m.group(1)
        label = m.group(2) if m.group(2) else target.split("/")[-1]
        slug = pub_slugs.get(target) or pub_slugs.get(target.split("/")[-1])
        if slug:
            return f'<a class="wl" href="{slug}.html">{label}</a>'
        return f'<span class="wl pending" title="詞條籌備中">{label}</span>'
    s = re.sub(r"\[\[([^\]|]+)\|?([^\]]*)\]\]", wl, s)
    # 一般 http 連結
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)",
               r'<a href="\2" target="_blank" rel="noopener">\1</a>', s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    # 信心標記 → 徽章
    s = re.sub(r"⟨(信心：[^⟩]+)⟩", r'<span class="conf">\1</span>', s)
    return s


def md2html(body, pub_slugs):
    lines = body.splitlines()
    html, i, n = [], 0, len(lines)
    para, display_title = [], None

    def flush():
        nonlocal para
        if para:
            html.append("<p>" + inline(" ".join(para), pub_slugs) + "</p>")
            para = []

    while i < n:
        line = lines[i]
        if line.startswith("```"):
            flush()
            i += 1
            block = []
            while i < n and not lines[i].startswith("```"):
                block.append(esc(lines[i]))
                i += 1
            html.append('<pre class="diagram">' + "\n".join(block) + "</pre>")
        elif line.startswith("# ") and display_title is None:
            flush()
            display_title = line[2:].strip()
        elif line.startswith("### "):
            flush()
            html.append("<h3>" + inline(line[4:], pub_slugs) + "</h3>")
        elif line.startswith("## "):
            flush()
            html.append("<h2>" + inline(line[3:], pub_slugs) + "</h2>")
        elif line.startswith("> "):
            flush()
            quote = []
            while i < n and lines[i].startswith(">"):
                quote.append(lines[i].lstrip("> "))
                i += 1
            html.append("<blockquote><p>" + inline(" ".join(quote), pub_slugs) + "</p></blockquote>")
            continue
        elif line.startswith("|"):
            flush()
            rows = []
            while i < n and lines[i].startswith("|"):
                rows.append([c.strip() for c in lines[i].strip("|").split("|")])
                i += 1
            html.append('<div class="tbl-wrap"><table>')
            html.append("<thead><tr>" + "".join(f"<th>{inline(c, pub_slugs)}</th>" for c in rows[0]) + "</tr></thead><tbody>")
            for r in rows[2:]:
                html.append("<tr>" + "".join(f"<td>{inline(c, pub_slugs)}</td>" for c in r) + "</tr>")
            html.append("</tbody></table></div>")
            continue
        elif line.startswith("- "):
            flush()
            items = []
            while i < n and lines[i].startswith("- "):
                item = [lines[i][2:]]
                i += 1
                while i < n and lines[i].startswith("  ") and not lines[i].lstrip().startswith("- "):
                    item.append(lines[i].strip())
                    i += 1
                items.append("<li>" + inline(" ".join(item), pub_slugs) + "</li>")
            html.append("<ul>" + "".join(items) + "</ul>")
            continue
        elif line.strip() == "":
            flush()
        else:
            para.append(line.strip())
        i += 1
    flush()
    return display_title, "\n".join(html)


PAGE_TMPL = None  # 於 main 讀入 templates/page.html


def build_page(entry, fm, display_title, body_html):
    meta_bits = [f'<span class="badge k-{entry["kind"]}">{KIND_LABEL[entry["kind"]]}</span>']
    if fm.get("source_count"):
        meta_bits.append(f'<span class="meta-item">語料 {fm["source_count"]} 件</span>')
    if fm.get("confidence"):
        conf_zh = {"high": "高", "medium": "中", "low": "低"}.get(fm["confidence"], fm["confidence"])
        meta_bits.append(f'<span class="meta-item">編譯信心 {conf_zh}</span>')
    if fm.get("compiled_at"):
        meta_bits.append(f'<span class="meta-item">編譯於 {fm["compiled_at"]}</span>')
    return (PAGE_TMPL
            .replace("{{TITLE}}", esc(display_title or fm.get("title", entry["slug"])))
            .replace("{{META}}", "".join(meta_bits))
            .replace("{{BODY}}", body_html))


def main():
    global PAGE_TMPL
    parser = argparse.ArgumentParser()
    parser.add_argument("--works-limit", type=int, default=None,
                         help="本機測試用：只取前 N 筆作品卡（省略＝全量）")
    args = parser.parse_args()

    PAGE_TMPL = (ROOT / "templates" / "page.html").read_text(encoding="utf-8")

    pub_slugs = {}
    for e in PUBLISH:
        stem = Path(e["src"]).stem
        pub_slugs[str(Path(e["src"]).with_suffix(""))] = e["slug"]  # concepts/緣側
        pub_slugs[stem] = e["slug"]

    entries = []
    failures = []
    (ROOT / "pages").mkdir(exist_ok=True)
    for e in PUBLISH:
        try:
            text = (WIKI / e["src"]).read_text(encoding="utf-8")
            fm, body = parse_frontmatter(text)
            body = strip_private_sections(body)
            display_title, body_html = md2html(body, pub_slugs)
            (ROOT / "pages" / f'{e["slug"]}.html').write_text(
                build_page(e, fm, display_title, body_html), encoding="utf-8")
            entries.append({
                "kind": e["kind"],
                "title": fm.get("title", Path(e["src"]).stem),
                "sub": display_title if display_title and display_title != fm.get("title") else "",
                "desc": re.sub(r"\[\[[^\]]*?([^\]/|]+)\]\]", r"\1", fm.get("description", ""))[:150],
                "tags": [],
                "mags": [],  # 由作品卡回填
                "page": f'pages/{e["slug"]}.html',
                "sources": int(fm.get("source_count", 0) or 0),
                "confidence": fm.get("confidence", ""),
            })
        except Exception as ex:
            failures.append((e["src"], repr(ex)))
            print(f'  !! 失敗 {e["src"]}：{ex!r}', file=sys.stderr)
    print(f"  頁面產出 {len(entries)}/{len(PUBLISH)}（失敗 {len(failures)}）")
    if failures:
        print("  失敗清單：", file=sys.stderr)
        for src, err in failures:
            print(f"    {src}: {err}", file=sys.stderr)

    # ---- 作品卡：優先用 Weaviate 全量匯出（works_full.json），未匯出前退回試做樣本 ----
    works_path = ROOT / "scripts" / "works_full.json"
    if not works_path.exists():
        works_path = ROOT / "scripts" / "works_sample.json"
    works = json.loads(works_path.read_text(encoding="utf-8"))
    if args.works_limit:
        works = works[:args.works_limit]
    wiki_mags = {}
    for w in works:
        mag = next((MAG_OF[k] for k in MAG_OF if w["origin"].startswith(k)), "")
        rel_slugs = w.get("related")
        if rel_slugs is None:  # 舊試做樣本格式（單一字串）回退相容
            rel_slugs = [w["related"]] if w.get("related") else []
        rel_titles = w.get("relatedTitles") or ([w["relatedTitle"]] if w.get("relatedTitle") else [])
        entries.append({
            "kind": "work",
            "title": w["title"],
            "sub": "",
            "desc": w.get("desc", ""),
            "designer": w["designer"],
            "origin": w["origin"],
            "mags": [mag] if mag else [],
            "related": rel_slugs,
            "relatedTitles": rel_titles,
        })
        for slug in rel_slugs:
            wiki_mags.setdefault(slug, set()).add(mag)
    for ent in entries:
        if ent.get("page"):
            slug = Path(ent["page"]).stem
            ent["mags"] = sorted(wiki_mags.get(slug, set()))

    # ---- 注入 index.html DATA 區塊 ----
    idx_path = ROOT / "index.html"
    idx = idx_path.read_text(encoding="utf-8")
    payload = "const DATA = " + json.dumps(entries, ensure_ascii=False) + ";"
    idx = re.sub(r"/\*__DATA_START__\*/.*?/\*__DATA_END__\*/",
                 "/*__DATA_START__*/" + payload + "/*__DATA_END__*/", idx, flags=re.S)
    idx_path.write_text(idx, encoding="utf-8")
    print(f"  DATA 注入 index.html：{len(entries)} 筆（理解頁 {len(PUBLISH)}＋作品卡 {len(works)}）")


if __name__ == "__main__":
    main()
