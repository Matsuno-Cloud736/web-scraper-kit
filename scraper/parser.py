"""HTML から設定どおりに値を取り出す。"""
import re
from typing import Dict, List, Optional
from urllib.parse import urljoin

from bs4 import BeautifulSoup, Tag

from .config import FieldRule

_NUMBER_RE = re.compile(r"-?\d[\d,]*(?:\.\d+)?")


def _raw_value(el: Tag, rule: FieldRule) -> str:
    if rule.attr:
        value = el.get(rule.attr, "")
        return " ".join(value) if isinstance(value, list) else str(value)
    return el.get_text(" ", strip=True)


def convert(value: str, rule: FieldRule, base_url: str = ""):
    value = (value or "").strip()
    if rule.regex:
        m = re.search(rule.regex, value)
        value = (m.group(1) if m and m.groups() else (m.group(0) if m else "")).strip()
    if rule.map:
        # class="star-rating Three" のように、値のどこかに対応表の語があれば置き換える
        for token in [value] + value.split():
            if token in rule.map:
                return rule.map[token]
        return rule.default
    if value == "":
        return rule.default
    if rule.type in ("number", "int"):
        m = _NUMBER_RE.search(value.replace("，", ","))
        if not m:
            return rule.default
        num = float(m.group(0).replace(",", ""))
        return int(num) if rule.type == "int" else num
    if rule.type == "url":
        return urljoin(base_url, value)
    return re.sub(r"\s+", " ", value)


def extract_field(scope: Tag, rule: FieldRule, base_url: str = ""):
    elements = scope.select(rule.selector) if rule.selector else [scope]
    if not elements:
        return rule.default
    if rule.all:
        values = [convert(_raw_value(el, rule), rule, base_url) for el in elements]
        return " | ".join(str(v) for v in values if v != "")
    return convert(_raw_value(elements[0], rule), rule, base_url)


def parse_items(html: str, item_selector: str, fields: Dict[str, FieldRule], base_url: str) -> List[dict]:
    soup = BeautifulSoup(html, "html.parser")
    return [{name: extract_field(item, rule, base_url) for name, rule in fields.items()}
            for item in soup.select(item_selector)]


def parse_detail(html: str, fields: Dict[str, FieldRule], base_url: str) -> dict:
    soup = BeautifulSoup(html, "html.parser")
    return {name: extract_field(soup, rule, base_url) for name, rule in fields.items()}


def find_next_page(html: str, selector: Optional[str], base_url: str) -> Optional[str]:
    if not selector:
        return None
    el = BeautifulSoup(html, "html.parser").select_one(selector)
    href = el.get("href") if el else None
    return urljoin(base_url, href) if href else None
