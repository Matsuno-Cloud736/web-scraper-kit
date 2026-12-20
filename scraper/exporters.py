"""結果の保存 (CSV / JSON)。"""
import csv
import json
from pathlib import Path
from typing import List


def _columns(rows: List[dict]) -> List[str]:
    cols: List[str] = []
    for row in rows:
        for key in row:
            if key not in cols:
                cols.append(key)
    return cols


def to_csv(rows: List[dict], path: Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:  # Excel で文字化けしないよう BOM 付き
        writer = csv.DictWriter(f, fieldnames=_columns(rows) or ["(no data)"], extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    return path


def to_json(rows: List[dict], path: Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def export(rows: List[dict], path: Path) -> Path:
    path = Path(path)
    if path.suffix.lower() == ".json":
        return to_json(rows, path)
    return to_csv(rows, path.with_suffix(".csv") if path.suffix.lower() != ".csv" else path)
