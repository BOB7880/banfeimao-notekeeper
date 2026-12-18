"""本地 Markdown 存储：一个目录就是全部家底，不建数据库。"""
from __future__ import annotations

import hashlib
import os
import re
from datetime import datetime
from pathlib import Path

from .classify import CATEGORIES, INBOX

LINE_RE = re.compile(r"^- \[( |x)\] (\d{4}-\d{2}-\d{2} \d{2}:\d{2}) (.+?) \[nk-([0-9a-f]{8})\]$")


class Vault:
    def __init__(self, root: str | os.PathLike = "vault"):
        self.root = Path(root).expanduser()

    # ---- 路径 ----
    def cat_file(self, category: str, when: datetime) -> Path:
        return self.root / category / when.strftime("%Y-%m.md")

    def digest_dir(self) -> Path:
        return self.root / "digest"

    def remind_dir(self) -> Path:
        return self.root / "remind"

    # ---- 写 ----
    @staticmethod
    def make_id(text: str, when: datetime) -> str:
        h = hashlib.sha256((text + when.isoformat()).encode("utf-8")).hexdigest()
        return h[:8]

    def add(self, text: str, when: datetime | None = None, category: str | None = None) -> dict:
        when = when or datetime.now()
        cat = category or INBOX
        line_text = " ".join((text or "").split())
        nid = self.make_id(line_text, when)
        p = self.cat_file(cat, when)
        p.parent.mkdir(parents=True, exist_ok=True)
        if not p.exists():
            p.write_text("# %s · %s\n\n" % (cat, when.strftime("%Y-%m")), encoding="utf-8")
        line = "- [ ] %s %s [nk-%s]\n" % (when.strftime("%Y-%m-%d %H:%M"), line_text, nid)
        with p.open("a", encoding="utf-8") as f:
            f.write(line)
        return {"id": nid, "category": cat, "text": line_text, "when": when, "path": str(p)}

    # ---- 读 ----
    def all_notes(self) -> list[dict]:
        out: list[dict] = []
        if not self.root.exists():
            return out
        for cat in CATEGORIES + (INBOX,):
            d = self.root / cat
            if not d.is_dir():
                continue
            for p in sorted(d.glob("*.md")):
                for ln in p.read_text(encoding="utf-8").splitlines():
                    m = LINE_RE.match(ln.strip())
                    if not m:
                        continue
                    out.append({
                        "done": m.group(1) == "x",
                        "when": datetime.strptime(m.group(2), "%Y-%m-%d %H:%M"),
                        "text": m.group(3),
                        "id": m.group(4),
                        "category": cat,
                        "path": str(p),
                    })
        return out

    def notes_on(self, day: datetime) -> list[dict]:
        return [n for n in self.all_notes() if n["when"].date() == day.date()]

    def notes_since(self, start: datetime, end: datetime) -> list[dict]:
        return [n for n in self.all_notes() if start.date() <= n["when"].date() <= end.date()]

    # ---- 标成「已经变成动作」 ----
    def mark_done(self, note_id: str) -> bool:
        for n in self.all_notes():
            if n["id"] == note_id:
                p = Path(n["path"])
                lines = p.read_text(encoding="utf-8").splitlines()
                for i, ln in enumerate(lines):
                    if "[nk-%s]" % note_id in ln:
                        lines[i] = ln.replace("- [ ] ", "- [x] ", 1)
                        p.write_text("\n".join(lines) + "\n", encoding="utf-8")
                        return True
        return False

    def write_report(self, kind: str, when: datetime, body: str) -> Path:
        d = self.digest_dir() if kind == "digest" else self.remind_dir()
        d.mkdir(parents=True, exist_ok=True)
        p = d / (when.strftime("%Y-%m-%d") + ".md")
        p.write_text(body, encoding="utf-8")
        return p
