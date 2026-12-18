"""四类归档：选题 / 客户 / 方法 / 踩坑。

故意做成纯规则、可解释、可改。分不清就放收件箱，不硬猜。
"""
from __future__ import annotations

CATEGORIES = ("选题", "客户", "方法", "踩坑")
INBOX = "收件箱"

# 每个类别的触发词。命中越多越往那一边走；打平就进收件箱。
KEYWORDS = {
    "选题": ["选题", "标题", "爆款", "文案", "脚本", "话题", "推文", "封面", "视频", "内容"],
    "客户": ["客户", "老板", "店家", "门店", "学员", "用户", "需求", "报价", "合作", "回访", "咨询"],
    "方法": ["方法", "流程", "步骤", "怎么做", "规律", "模型", "技巧", "工具", "做法", "经验", "SOP"],
    "踩坑": ["踩坑", "坑", "翻车", "错了", "失败", "亏", "返工", "投诉", "踩雷", "教训", "被罚"],
}

# 说了这句，就当闲聊，直接忽略，不记录。
IGNORE_MARKERS = ("随便聊聊", "闲聊一下", "随便说说")


def is_chitchat(text: str) -> bool:
    return any(m in (text or "") for m in IGNORE_MARKERS)


def classify(text: str) -> str | None:
    """返回类别名。

    规则可解释：命中词多的赢；打平看谁的关键词先出现；
    全没命中返回 None —— 进收件箱，不硬猜。
    """
    t = text or ""
    scores = {k: sum(1 for w in ws if w in t) for k, ws in KEYWORDS.items()}
    best = max(scores.values())
    if best == 0:
        return None
    winners = [k for k, v in scores.items() if v == best]
    if len(winners) == 1:
        return winners[0]

    def first_pos(cat: str) -> int:
        pos = [t.find(w) for w in KEYWORDS[cat] if w in t]
        return min(pos) if pos else len(t) + 1

    winners.sort(key=first_pos)
    if first_pos(winners[0]) == first_pos(winners[1]):
        return None
    return winners[0]
