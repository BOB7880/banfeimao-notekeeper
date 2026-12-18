"""提醒：每周一早上，把近七天还没变成动作的条目标出来。"""
from __future__ import annotations

from datetime import datetime, timedelta


def build(vault, day: datetime | None = None, days: int = 7) -> tuple[str, object]:
    day = day or datetime.now()
    start = day - timedelta(days=days - 1)
    notes = [n for n in vault.notes_since(start, day) if not n["done"]]
    out = ["# %s 提醒：还没变成动作的（近 %d 天）" % (day.strftime("%Y-%m-%d"), days), ""]
    if not notes:
        out.append("都动过了，没有欠账。")
    else:
        for n in notes:
            out.append("- %s · %s [nk-%s]" % (n["when"].strftime("%m-%d %H:%M"), n["text"], n["id"]))
    text = "\n".join(out) + "\n"
    path = vault.write_report("remind", day, text)
    return text, path
