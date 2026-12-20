"""一覧ページの巡回 → (必要なら) 詳細ページの取得 → 結果のまとめ。"""
import logging
from typing import Callable, List, Optional

from .config import ScrapeConfig
from .fetcher import FetchError, PoliteFetcher
from .parser import find_next_page, parse_detail, parse_items

log = logging.getLogger(__name__)


def scrape(config: ScrapeConfig, fetcher: Optional[PoliteFetcher] = None,
           on_progress: Optional[Callable[[str], None]] = None) -> List[dict]:
    fetcher = fetcher or PoliteFetcher(config.user_agent, config.delay_sec)
    say = on_progress or (lambda msg: None)
    rows: List[dict] = []
    seen_urls = set()
    url: Optional[str] = config.start_url
    page = 0

    while url and page < config.max_pages and url not in seen_urls:
        seen_urls.add(url)
        page += 1
        html = fetcher.get(url)
        items = parse_items(html, config.item_selector, config.fields, url)
        say(f"{page} ページ目: {len(items)} 件 ({url})")
        rows.extend(items)
        url = find_next_page(html, config.next_page_selector, url)

    if config.detail:
        for i, row in enumerate(rows, start=1):
            detail_url = row.get(config.detail.url_field)
            if not detail_url:
                continue
            try:
                row.update(parse_detail(fetcher.get(detail_url), config.detail.fields, detail_url))
            except FetchError as e:
                log.warning("詳細ページを取得できませんでした: %s", e)
                row["_error"] = str(e)
            if i % 10 == 0 or i == len(rows):
                say(f"詳細ページ: {i}/{len(rows)}")

    return _dedupe(rows)


def _dedupe(rows: List[dict]) -> List[dict]:
    """同じ内容の行 (ページをまたいだ重複など) を除く。"""
    seen, out = set(), []
    for row in rows:
        key = tuple(sorted((k, str(v)) for k, v in row.items()))
        if key not in seen:
            seen.add(key)
            out.append(row)
    return out
