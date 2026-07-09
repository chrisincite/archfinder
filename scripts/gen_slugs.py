#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""掃 archwiki/wiki 全部 md frontmatter，產生 archfinder 發佈用 slug 對照表。

規則（見 handoffs/archfinder.md 第五節 Phase 1 裁決）：
  architects：優先用 aliases 裡的拉丁字母個人姓名反轉成「姓-名」；
              ASCII 事務所名直接 slugify；其餘（複姓組合／事務所無拉丁別名）
              人工校對後寫入 OVERRIDES。
  concepts／methods：日文建築詞彙用羅馬字，中文/漢語概念詞意譯英文 → TRANSLATIONS。
  regions／types：意譯英文 → TRANSLATIONS。

輸出：scripts/publish.json（[{src, slug, kind}]，190 筆）。
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WIKI = Path.home() / "Documents" / "archwiki" / "wiki"

KIND_OF_DIR = {"architects": "architect", "concepts": "concept", "methods": "method",
               "regions": "region", "types": "type"}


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
                if v.startswith("[") and v.endswith("]"):
                    fm[k] = [x.strip() for x in re.split(r"[,，]", v[1:-1]) if x.strip()]
                else:
                    fm[k] = v.strip('"')
                cur = None
    return fm


def slugify(s):
    s = s.lower()
    s = re.sub(r"[.'’]", "", s)
    s = re.sub(r"[^a-z0-9]+", "-", s)
    return s.strip("-")


def reverse_given_family(alias):
    given, family = alias.split(" ", 1)
    return slugify(f"{family}-{given}")


# ---- 人工校對表（75 筆 needs-review ＋ 6 筆 latin_alias 例外，見 Phase 1 校對）----
ARCHITECT_OVERRIDES = {
    "原田真宏+原田麻魚": "mount-fuji-architects-studio",
    "大西麻貴+百田有希": "o-h",
    "はりゅうウッドスタジオ": "haryu-wood-studio",
    "ウルトラスタジオ": "ultra-studio",
    "ツバメアーキテクツ": "tsubame-architects",
    "ヨコミゾマコト": "yokomizo-makoto",
    "万代基介": "mandai-motosuke",
    "三分一博志": "sambuichi-hiroshi",
    "三家大地": "mitsuya-taichi",
    "三菱地所設計": "mitsubishi-jisho-sekkei",
    "下川徹": "shimokawa-toru",
    "中村好文": "nakamura-yoshifumi",
    "乃村工藝社": "nomura-designers",
    "久米設計": "kume-sekkei",
    "乾久美子": "inui-kumiko",
    "仲俊治+宇野悠里": "naka-uno",
    "伊藤博之": "ito-hiroyuki",
    "佐藤総合計画": "axs-satow",
    "保坂猛": "hosaka-takeshi",
    "元木大輔": "ddaa",
    "八島正年＋八島夕子": "yashima-architects",
    "北山恒": "kitayama-ko",
    "古澤大輔": "furusawa-daisuke",
    "吉村理": "yoshimura-osamu",
    "坂茂": "ban-shigeru",
    "堀部安嗣": "horibe-yasushi",
    "増田信吾+大坪克亘": "masuda-otsubo",
    "大成建設": "taisei-corporation",
    "大林組": "obayashi-corporation",
    "宇野友明": "uno-tomoaki",
    "安井建築設計事務所": "yasui-architects-engineers",
    "宮城島崇人": "miyagoshima-takahito",
    "富永大毅＋藤間弥恵": "tatta",
    "小嶋一浩+赤松佳珠子": "cat-architects",
    "山下設計": "yamashita-sekkei",
    "山崎健太郎": "yamazaki-kentaro",
    "山田誠一": "yamada-seiichi",
    "岸本和彦": "kishimoto-kazuhiko",
    "島田陽": "shimada-yo",
    "川口通正": "kawaguchi-michimasa",
    "川島範久": "kawashima-norihisa",
    "川本敦史+川本まゆみ": "ma-style-architects",
    "平瀬有人+平瀬祐子": "hirase-architects",
    "戸田建設": "toda-corporation",
    "手塚貴晴+手塚由比": "tezuka-architects",
    "日建設計": "nikken-sekkei",
    "日本設計": "nihon-sekkei",
    "末光弘和+末光陽子": "suep",
    "村山徹+加藤亜矢子": "mtka",
    "東畑建築事務所": "tohata-architects-engineers",
    "栗原健太郎+岩月美穂": "studio-velocity",
    "梓設計": "azusa-sekkei",
    "森清敏+川村奈津子": "mds",
    "横河健": "yokogawa-ken",
    "武井誠+鍋島千恵": "tna",
    "浜田晶則": "hamada-aki",
    "清水建設": "shimizu-corporation",
    "田根剛": "tane-tsuyoshi",
    "石上純也": "ishigami-junya",
    "石本建築事務所": "ishimoto",
    "神家昭雄": "kamiya-akio",
    "竹中工務店": "takenaka-corporation",
    "竹原義二": "takehara-yoshiji",
    "竹口健太郎+山本麻子": "alphaville",
    "納谷学+納谷新": "naya-architects",
    "能作淳平": "nosaku-junpei",
    "藤本壯介": "fujimoto-sou",
    "野沢正光": "nozawa-masamitsu",
    "長坂常": "nagasaka-jo",
    "関谷昌人": "sekiya-masato",
    "須藤剛": "sudo-tsuyoshi",
    "香川貴範＋岸上純子": "spacespace",
    "駒田剛司+駒田由香": "komada-architects-office",
    "高野洋平＋森田祥子／MARU。architecture": "maru-architecture",
    "鹿島建設": "kajima-corporation",
    # latin_alias_single 例外：alias 實為事務所品牌名或已是「姓-名」序，不可反轉
    "早草睦恵": "cell-space",
    "浅利幸男": "love-architecture",
    "青木茂": "refining-architecture",
    "高橋一平": "takahashi-ippei",
    "成瀬・猪熊": "naruse-inokuma",
    "木村松本": "kimura-matsumoto",
    "古森弘一": "komori-koichi",
    "NTTファシリティーズ": "ntt-facilities",
    "アトリエ・ワン": "atelier-bow-wow",
    "ドットアーキテクツ": "dot-architects",
    "芦沢啓治": "ishinomaki-laboratory",
}

# ---- concepts／methods／regions／types：日文詞羅馬字／中文概念意譯英文（人工裁決）----
TRANSLATIONS = {
    "concepts/中庭.md": "nakaniwa",
    "concepts/吹抜.md": "fukinuke",
    "concepts/土間.md": "doma",
    "concepts/緣側.md": "engawa",
    "concepts/公共性.md": "publicness",
    "concepts/半屋外.md": "semi-outdoor",
    "concepts/大屋根.md": "oyane",
    "concepts/通り庭.md": "toriniwa",
    "concepts/中間領域.md": "in-between-zone",
    "concepts/内外連続.md": "inside-outside-continuity",
    "concepts/地域再生.md": "regional-revival",
    "concepts/災害復興.md": "disaster-recovery",
    "concepts/改造・再生.md": "renovation-regeneration",
    "methods/DLT・CLT.md": "dlt-clt",
    "methods/壁式RC.md": "rc-wall",
    "methods/木格柵.md": "wood-lattice",
    "methods/混構造.md": "hybrid-structure",
    "methods/鋼骨造.md": "steel-structure",
    "methods/集成材.md": "glulam",
    "methods/木造系統.md": "timber-system",
    "methods/木造軸組.md": "post-and-beam",
    "methods/耐火木造.md": "fire-resistant-timber",
    "methods/清水混凝土.md": "exposed-concrete",
    "regions/海外作品.md": "overseas-works",
    "types/圖書館.md": "library",
}


def gen_architect_slug(entity, aliases, method_note):
    if entity in ARCHITECT_OVERRIDES:
        return ARCHITECT_OVERRIDES[entity], "override"
    if re.match(r"^[A-Za-z0-9 .'&+/-]+$", entity):
        return slugify(entity), "ascii-entity"
    cand = [a for a in aliases
            if re.match(r"^[A-Z][a-zA-Z.'-]+\s+[A-Z][a-zA-Z.'-]+$", a) and not a.isupper()]
    if len(cand) == 1 and "+" not in entity and "＋" not in entity:
        return reverse_given_family(cand[0]), "latin-alias-reversed"
    return None, "unresolved"


def main():
    entries = []
    seen = {}
    unresolved = []

    for d, kind in KIND_OF_DIR.items():
        for f in sorted((WIKI / d).glob("*.md")):
            rel = f"{d}/{f.name}"
            text = f.read_text(encoding="utf-8")
            fm = parse_fm(text)
            entity = fm.get("entity", f.stem)
            aliases = fm.get("aliases", [])

            if kind == "architect":
                slug, method = gen_architect_slug(entity, aliases, "")
                if slug is None:
                    unresolved.append(rel)
                    continue
            else:
                slug = TRANSLATIONS.get(rel)
                if slug is None:
                    unresolved.append(rel)
                    continue
                method = "translation"

            if not re.match(r"^[a-z0-9-]+$", slug):
                sys.exit(f"slug 不符規範 {slug!r}（來自 {rel}）")

            if slug in seen:
                n = 2
                base = slug
                while f"{base}-{n}" in seen:
                    n += 1
                slug = f"{base}-{n}"
            seen[slug] = rel

            entries.append({"src": rel, "slug": slug, "kind": kind})

    if unresolved:
        print(f"!! {len(unresolved)} 筆未解析（需補 OVERRIDES／TRANSLATIONS）：", file=sys.stderr)
        for u in unresolved:
            print("   ", u, file=sys.stderr)
        sys.exit(1)

    out = ROOT / "scripts" / "publish.json"
    out.write_text(json.dumps(entries, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"寫入 {out}：{len(entries)} 筆（190 應全數涵蓋）")


if __name__ == "__main__":
    main()
