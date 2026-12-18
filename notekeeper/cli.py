"""半肥猫记事员 · 命令行入口。

只说一句话的助理：接到就记，不评判，不给建议。
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime

from . import classify as C
from .digest import build as build_digest
from .remind import build as build_remind
from .store import Vault


def _reply(text: str) -> str:
    """他说话的样子：短，一行，不写小作文。"""
    return text


def cmd_add(a) -> int:
    if C.is_chitchat(a.text):
        print(_reply("（闲聊，不记）"))
        return 0
    cat = a.cat or C.classify(a.text)
    v = Vault(a.vault)
    if cat is None:
        r = v.add(a.text, category=C.INBOX)
        print(_reply("记下了，先放收件箱。"))
    else:
        r = v.add(a.text, category=cat)
        print(_reply("记下了，归到%s类。" % cat))
    if a.json:
        print(json.dumps(r, ensure_ascii=False, default=str))
    return 0


def cmd_digest(a) -> int:
    v = Vault(a.vault)
    day = datetime.strptime(a.date, "%Y-%m-%d") if a.date else datetime.now()
    text, path = build_digest(v, day)
    print(text, end="")
    print("\n已写入：%s" % path, file=sys.stderr)
    return 0


def cmd_remind(a) -> int:
    v = Vault(a.vault)
    day = datetime.strptime(a.date, "%Y-%m-%d") if a.date else datetime.now()
    text, path = build_remind(v, day, days=a.days)
    print(text, end="")
    print("\n已写入：%s" % path, file=sys.stderr)
    return 0


def cmd_done(a) -> int:
    v = Vault(a.vault)
    ok = v.mark_done(a.id)
    print("标好了。" if ok else "没找到这条：%s" % a.id)
    return 0 if ok else 1


def cmd_stats(a) -> int:
    v = Vault(a.vault)
    notes = v.all_notes()
    print("一共 %d 条，已变成动作 %d 条。" % (len(notes), sum(1 for n in notes if n["done"])))
    for cat in C.CATEGORIES + (C.INBOX,):
        rows = [n for n in notes if n["category"] == cat]
        if rows:
            print("  %s：%d 条" % (cat, len(rows)))
    return 0


def cmd_serve(a) -> int:
    from .server import serve
    serve(Vault(a.vault), port=a.port, host=a.host)
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="notekeeper", description="半肥猫记事员：只做记录，不做建议")
    p.add_argument("--vault", default="vault", help="知识库目录，默认 ./vault")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("add", help="丢一句话进来")
    s.add_argument("text")
    s.add_argument("--cat", choices=list(C.CATEGORIES), help="手动指定类别")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_add)

    s = sub.add_parser("digest", help="每天收工：当天新增清单")
    s.add_argument("--date")
    s.set_defaults(fn=cmd_digest)

    s = sub.add_parser("remind", help="每周一：近七天还没变成动作的")
    s.add_argument("--date")
    s.add_argument("--days", type=int, default=7)
    s.set_defaults(fn=cmd_remind)

    s = sub.add_parser("done", help="标成已经变成动作")
    s.add_argument("id")
    s.set_defaults(fn=cmd_done)

    s = sub.add_parser("stats", help="看一眼账")
    s.set_defaults(fn=cmd_stats)

    s = sub.add_parser("serve", help="起一个本地 HTTP 入口")
    s.add_argument("--port", type=int, default=8787)
    s.add_argument("--host", default="127.0.0.1")
    s.set_defaults(fn=cmd_serve)

    a = p.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
