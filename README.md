# archfinder — 日本建築 逆引き辭典（公開版）

把本機 archwiki／ArchProject3 的**可公開層**做成 faceted browse 靜態網站：左側分類欄＋搜尋＋雜誌 chips＋卡片牆，參考 KAWAI「Claude Code 逆引き辞典」的目的導向界面。

- 正式部署目標（規劃）：獨立 public repo `chrisincite/archfinder` → GitHub Pages → `https://chrisincite.github.io/archfinder/`
- 目前狀態：**試做階段**——架構完成＋2 個詳細頁（緣側／篠崎弘之）＋22 張作品 metadata 卡，待 Chris 確認後全面鋪開

## 可公開性原則（HARD GATE）

| 內容 | 公開？ | 說明 |
|---|---|---|
| archwiki 理解頁全文（architects/concepts/methods/…） | ✅ | LLM 編譯的**原創詮釋散文**，非雜誌原文 |
| 作品 metadata（作品名／設計者／出處期別／類型／地域） | ✅ | 客觀事實資訊，卡片形式 |
| ArchProject3 content 全文（雜誌翻譯改寫） | ❌ | 著作權風險，永不上站 |
| 誌面掃描圖（assets/works/） | ❌ | 掃描物，永不上站 |
| `## 🧑 人類策展` 區塊 | ❌ | 內部策展備忘，build 時剝除 |
| `## compiled_from`（Weaviate UUID） | ❌ | 內部追溯資訊，build 時剝除 |
| 本機路徑／token／批次進度 | ❌ | 同個人網站慣例 |

## 目錄結構

```
archfinder/
  index.html            ← 瀏覽 UI（零框架、CSS/JS 全內聯；資料由 build.py 注入 DATA 區塊）
  pages/<slug>.html     ← 詳細頁（由 build.py 從 archwiki md 轉出，slug 純 ASCII）
  scripts/build.py      ← 建站腳本：讀 archwiki md → 剝除非公開區塊 → md→HTML → 注入卡片資料
  scripts/works_sample.json ← 試做期作品卡資料（鋪開後改由 Weaviate 匯出 metadata）
```

## Build

```bash
python3 scripts/build.py   # 讀 ~/Documents/archwiki/wiki/ 內 PUBLISH 清單 → 重生 pages/ 與 index.html 的 DATA 區塊
```

發佈清單（PUBLISH）與 slug 對照表都在 `build.py` 頂部；新增詞條＝在清單加一行（slug 用羅馬字，路徑純 ASCII）再重跑。

## 全面鋪開時的待辦

1. PUBLISH 清單擴到全部 190 篇 wiki 理解頁（architects 165／concepts 13／methods 10／regions 1／types 1）；slug 羅馬字對照可半自動（pykakasi）＋人工校
2. 作品卡改由 Weaviate 匯出：7,459 件 metadata-only（title／designer／origin／category_meta），gzip 後 <1MB
3. category_meta 目前只覆蓋新建築（2,782/7,459）——住宅特集／商店建築回填後分類側欄才完整
4. 部署：建 public repo＋Pages，主站（chrisincite.github.io）工具棚與專案卡掛連結

## 設計

配色與字體沿用 CHRIS OS 個人網站 token（和紙米白／墨藍／靛藍／朱紅／金；Noto Serif TC＋Fira Code），視覺上是同一品牌的子站。中文標點一律全形。
