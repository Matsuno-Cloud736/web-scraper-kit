"""設定ファイル (JSON) の読み込みと検証。"""
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Optional

FIELD_TYPES = {"text", "number", "int", "url"}


@dataclass
class FieldRule:
    selector: str = ""          # CSS セレクタ。空なら要素 (行) 自身
    attr: Optional[str] = None  # 取り出す属性 (href, title, class など)。省略時はテキスト
    type: str = "text"          # text / number / int / url
    regex: Optional[str] = None # 値から抜き出す正規表現 (最初のグループ)
    map: Optional[Dict[str, object]] = None  # 値の置き換え (例: "Three" → 3)
    all: bool = False           # true なら一致した全要素を " | " でつなぐ
    default: object = ""


@dataclass
class DetailRule:
    url_field: str
    fields: Dict[str, FieldRule]


@dataclass
class ScrapeConfig:
    name: str
    start_url: str
    item_selector: str
    fields: Dict[str, FieldRule]
    next_page_selector: Optional[str] = None
    max_pages: int = 1
    delay_sec: float = 1.0
    detail: Optional[DetailRule] = None
    user_agent: str = "Mozilla/5.0 (compatible; web-scraper-kit/1.0)"
    extra: dict = field(default_factory=dict)


def _field(name: str, raw: dict) -> FieldRule:
    rule = FieldRule(**raw)
    if rule.type not in FIELD_TYPES:
        raise ValueError(f"項目 {name} の type は {sorted(FIELD_TYPES)} のどれかにしてください")
    return rule


def parse_config(raw: dict) -> ScrapeConfig:
    for key in ("name", "start_url", "item_selector", "fields"):
        if key not in raw:
            raise ValueError(f"設定に {key} がありません")
    if not raw["fields"]:
        raise ValueError("fields に1つ以上の項目を書いてください")
    if raw.get("delay_sec", 1.0) < 0.5:
        raise ValueError("相手のサーバーに負担をかけないよう、delay_sec は 0.5 秒以上にしてください")
    detail = None
    if raw.get("detail"):
        d = raw["detail"]
        if d.get("url_field") not in raw["fields"]:
            raise ValueError("detail.url_field は fields にある項目名にしてください")
        detail = DetailRule(url_field=d["url_field"],
                            fields={k: _field(k, v) for k, v in d.get("fields", {}).items()})
    known = {"name", "start_url", "item_selector", "fields", "next_page_selector", "max_pages",
             "delay_sec", "detail", "user_agent"}
    return ScrapeConfig(
        name=raw["name"],
        start_url=raw["start_url"],
        item_selector=raw["item_selector"],
        fields={k: _field(k, v) for k, v in raw["fields"].items()},
        next_page_selector=raw.get("next_page_selector"),
        max_pages=int(raw.get("max_pages", 1)),
        delay_sec=float(raw.get("delay_sec", 1.0)),
        detail=detail,
        user_agent=raw.get("user_agent", ScrapeConfig.user_agent),
        extra={k: v for k, v in raw.items() if k not in known},
    )


def load_config(path: Path) -> ScrapeConfig:
    return parse_config(json.loads(Path(path).read_text(encoding="utf-8")))
