"""コマンドラインの入口。

例:
  python -m scraper configs/books_toscrape.json
  python -m scraper configs/books_toscrape.json --out output/books.json --max-pages 2
"""
import argparse
import logging
import sys
from pathlib import Path

from .config import load_config
from .exporters import export
from .fetcher import FetchError
from .runner import scrape


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="設定ファイルどおりに Web ページから情報を集めて CSV / JSON に保存します。")
    parser.add_argument("config", help="設定ファイル (JSON)")
    parser.add_argument("--out", help="出力先 (.csv か .json)。省略時は output/<name>.csv")
    parser.add_argument("--max-pages", type=int, help="一覧ページの最大数 (設定ファイルより優先)")
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO if args.verbose else logging.WARNING, format="%(levelname)s %(message)s")

    try:
        config = load_config(Path(args.config))
    except (OSError, ValueError) as e:
        print(f"設定ファイルを読み込めませんでした: {e}", file=sys.stderr)
        return 1
    if args.max_pages:
        config.max_pages = args.max_pages

    try:
        rows = scrape(config, on_progress=print)
    except FetchError as e:
        print(f"取得に失敗しました: {e}", file=sys.stderr)
        return 1

    out = export(rows, Path(args.out or f"output/{config.name}.csv"))
    print(f"{len(rows)} 件を保存しました: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
