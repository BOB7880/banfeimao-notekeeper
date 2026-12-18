from datetime import datetime, timedelta

import pytest

from notekeeper import classify as C
from notekeeper.digest import build as build_digest
from notekeeper.remind import build as build_remind
from notekeeper.store import Vault


def test_classify_four_categories():
    assert C.classify("这条选题明天拍：店门口那面镜子") == "选题"
    assert C.classify("客户说他们买了工具团队还是没人用") == "客户"
    assert C.classify("以后遇到这种情况先停手再想，这是个方法") == "方法"
    assert C.classify("上次那条视频翻车了，是个教训") == "踩坑"


def test_classify_unknown_goes_to_inbox_not_guessed():
    assert C.classify("今天天气不错") is None


def test_classify_tie_goes_to_earlier_word():
    # 客户 在前、工具 在后 → 归客户
    assert C.classify("客户说他们买了工具团队还是没人用") == "客户"


def test_chitchat_is_ignored():
    assert C.is_chitchat("随便聊聊吧")
    assert not C.is_chitchat("记一条客户原话")


def test_add_and_read(tmp_path):
    v = Vault(tmp_path)
    when = datetime(2026, 12, 18, 14, 20)
    r = v.add("客户说他们买了工具团队还是没人用", when=when, category="客户")
    assert r["category"] == "客户"
    assert len(r["id"]) == 8
    notes = v.all_notes()
    assert len(notes) == 1
    assert notes[0]["text"].startswith("客户说")
    assert notes[0]["done"] is False


def test_digest_groups_by_category(tmp_path):
    v = Vault(tmp_path)
    day = datetime(2026, 12, 18, 20, 0)
    v.add("这是一个选题", when=day, category="选题")
    v.add("这是个方法", when=day, category="方法")
    text, path = build_digest(v, day)
    assert "## 选题（1 条）" in text
    assert "## 方法（1 条）" in text
    assert "客户" not in text
    assert path.exists()


def test_remind_only_unactioned(tmp_path):
    v = Vault(tmp_path)
    day = datetime(2026, 12, 18, 9, 0)
    r1 = v.add("这条要变成动作", when=day, category="方法")
    v.add("这条已经动过了", when=day, category="方法")
    v.mark_done([n for n in v.all_notes() if n["text"] == "这条已经动过了"][0]["id"])
    text, _ = build_remind(v, day + timedelta(days=1), days=7)
    assert "这条要变成动作" in text
    assert "这条已经动过了" not in text
    assert r1["id"] in text


def test_remind_window_excludes_old(tmp_path):
    v = Vault(tmp_path)
    old = datetime(2026, 12, 1, 9, 0)
    v.add("很久以前的一条", when=old, category="方法")
    text, _ = build_remind(v, datetime(2026, 12, 18), days=7)
    assert "很久以前的一条" not in text


def test_mark_done_twice_is_safe(tmp_path):
    v = Vault(tmp_path)
    r = v.add("一条", when=datetime(2026, 12, 18), category="方法")
    assert v.mark_done(r["id"]) is True
    assert v.mark_done(r["id"]) is True
    assert v.mark_done("deadbeef") is False
