# 設定ファイルで動く汎用 Web スクレイパー

**JSON の設定ファイルを書くだけで**、一覧ページの巡回・詳細ページの取得・CSV / JSON への保存までを行うツールです。
サイトごとにプログラムを書き直す必要がないので、対象サイトが変わっても設定の変更だけで対応できます。

## できること

| 機能 | 内容 |
|---|---|
| 一覧ページの巡回 | 「次へ」リンクをたどって複数ページを取得 (同じページへの無限ループを防止) |
| 詳細ページの取得 | 一覧の各行のリンク先から、追加の項目を取得して同じ行にまとめる |
| 値の整形 | 数値 (「¥1,280」→ 1280)、相対 URL → 絶対 URL、正規表現での抜き出し、値の置き換え |
| 保存 | Excel で文字化けしない CSV (BOM 付き) / JSON |
| マナーと安定性 | robots.txt の確認、アクセス間隔 (0.5 秒未満は設定エラー)、429・5xx の自動再試行、文字コードの自動判定 (Shift_JIS のサイトにも対応) |

## 使い方

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# デモ: スクレイピング練習用サイトから書籍情報を取得
python -m scraper configs/books_toscrape.json

# 出力形式やページ数を指定
python -m scraper configs/books_toscrape.json --out output/books.json --max-pages 3
```

出力例 (`output/books_toscrape.csv`):

| title | price | rating | in_stock | upc | stock_count | category |
|---|---|---|---|---|---|---|
| A Light in the Attic | 51.77 | 3 | True | a897fe39b1053632 | 22 | Poetry |
| Tipping the Velvet | 53.74 | 1 | True | 90fa61229261140a | 20 | Historical Fiction |

## 設定ファイルの書き方

```json
{
  "name": "my_site",
  "start_url": "https://example.com/list?page=1",
  "item_selector": ".item",
  "fields": {
    "title": {"selector": ".title"},
    "price": {"selector": ".price", "type": "int"},
    "url":   {"selector": "a", "attr": "href", "type": "url"}
  },
  "next_page_selector": "a.next",
  "max_pages": 5,
  "delay_sec": 2.0
}
```

| 項目 | 内容 |
|---|---|
| `item_selector` | 1件分のまとまり (行) を表す CSS セレクタ |
| `fields.<名前>.selector` | 行の中で値を取る場所。省略すると行そのもの |
| `attr` | テキストの代わりに属性を取る (`href`, `title`, `class` など) |
| `type` | `text` / `number` / `int` / `url` |
| `regex` | 値から正規表現で抜き出す (最初のグループ) |
| `map` | 値の置き換え表 (例: `{"Three": 3}`) |
| `all` | `true` なら一致した全要素を「 \| 」でつなぐ |
| `detail` | 詳細ページから取る項目 (`url_field` にリンクの項目名を指定) |

ひな形は `configs/template.json` にあります。

## 構成

```
scraper/
  config.py     設定の読み込みと検証
  fetcher.py    取得 (robots.txt・間隔・再試行・文字コード)
  parser.py     HTML からの値の取り出しと整形
  runner.py     ページ巡回と詳細取得
  exporters.py  CSV / JSON 保存
configs/        設定ファイルの例
tests/          テスト (python -m unittest discover tests、ネットワーク不要)
```

## 利用上の注意

スクレイピングを行う前に、対象サイトの利用規約と robots.txt を確認してください。
このツールは robots.txt で禁止されたページを取得せず、アクセス間隔も空けますが、規約で自動取得が禁止されているサイトには使わないでください。
取得した文章・画像などには著作権があります。社内での分析など法律で認められた範囲を超えて公開・再配布するときは、権利者の許可を確認してください。個人情報を含むページは、個人情報保護法に沿って扱ってください。
デモの `books.toscrape.com` は、スクレイピングの練習用に公開されているサイトです。

## 導入先に合わせた拡張例

- JavaScript で描画されるサイトへの対応 (Playwright)
- Google スプレッドシートへの直接書き込み
- 定期実行と差分の通知 (新着・価格変動など)

## 動作環境

Python 3.9 以上 / requests / beautifulsoup4

## ライセンス

MIT License です。詳しくは [LICENSE](LICENSE) を参照してください。
