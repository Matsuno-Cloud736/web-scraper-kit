"""ページの取得。robots.txt の確認・アクセス間隔・リトライ・文字コード判定を行う。"""
import logging
import time
import urllib.robotparser
from typing import Dict, Optional
from urllib.parse import urljoin, urlparse

import requests

log = logging.getLogger(__name__)

RETRY_STATUS = {429, 500, 502, 503, 504}


class FetchError(RuntimeError):
    pass


class PoliteFetcher:
    def __init__(self, user_agent: str, delay_sec: float = 1.0, max_retries: int = 3,
                 session: Optional[requests.Session] = None, timeout: float = 20.0):
        self.user_agent = user_agent
        self.delay_sec = delay_sec
        self.max_retries = max_retries
        self.timeout = timeout
        self.session = session or requests.Session()
        self.session.headers.update({"User-Agent": user_agent, "Accept-Language": "ja,en;q=0.8"})
        self._robots: Dict[str, urllib.robotparser.RobotFileParser] = {}
        self._last = 0.0

    def allowed(self, url: str) -> bool:
        """robots.txt で取得が許可されているか。robots.txt が無いサイトは許可とみなす。"""
        base = "{0.scheme}://{0.netloc}".format(urlparse(url))
        if base not in self._robots:
            rp = urllib.robotparser.RobotFileParser()
            try:
                res = self.session.get(urljoin(base, "/robots.txt"), timeout=self.timeout)
                rp.parse(res.text.splitlines() if res.status_code == 200 else [])
            except requests.RequestException:
                rp.parse([])
            self._robots[base] = rp
        return self._robots[base].can_fetch(self.user_agent, url)

    def _wait(self):
        wait = self.delay_sec - (time.monotonic() - self._last)
        if wait > 0:
            time.sleep(wait)
        self._last = time.monotonic()

    def get(self, url: str) -> str:
        if not self.allowed(url):
            raise FetchError(f"robots.txt で禁止されているため取得しません: {url}")
        for attempt in range(1, self.max_retries + 1):
            self._wait()
            try:
                res = self.session.get(url, timeout=self.timeout)
            except requests.RequestException as e:
                log.warning("接続エラー (%d/%d): %s", attempt, self.max_retries, e)
            else:
                if res.status_code == 200:
                    # ヘッダーに文字コードが無い日本語サイト (Shift_JIS など) にも対応
                    if not res.encoding or res.encoding.lower() == "iso-8859-1":
                        res.encoding = res.apparent_encoding
                    return res.text
                if res.status_code not in RETRY_STATUS:
                    raise FetchError(f"HTTP {res.status_code}: {url}")
                log.warning("HTTP %d (%d/%d): %s", res.status_code, attempt, self.max_retries, url)
            time.sleep(min(2 ** attempt, 30))  # だんだん間隔を空けて再試行
        raise FetchError(f"{self.max_retries} 回試しても取得できませんでした: {url}")
