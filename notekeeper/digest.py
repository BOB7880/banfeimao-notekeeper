"""理清：每天收工一份当天新增清单，按四类分开，每条只留一行。"""
from __future__ import annotations

from datetime import datetime

from .classify import CATEGORIES, INBOX


def render(notes: list[dict], day: datetime) -> str:
    out = ["# %s 新增清单" % day.strftime("%Y-%m-%d"), ""]
    if not notes:
        out.append("今天没有新记的。")
        return "\n".join(out) + "\n"
    for cat in CATEGORIES + (INBOX,):
        rows = [n for n in notes if n["category"] == cat]
        if not rows:
            continue
        out.append("## %s（%d 条）" % (cat, len(rows)))
        for n in rows:
            mark = "x" if n["done"] else " "
            out.append("- [%s] %s [nk-%s]" % (mark, n["text"], n["id"]))
        out.append("")
    return "\n".join(out).rstrip() + "\n"


def build(vault, day: datetime | None = None) -> tuple[str, object]:
    day = day or datetime.now()
    notes = vault.notes_on(day)
    text = render(notes, day)
    path = vault.write_report("digest", day, text)
    return text, path
