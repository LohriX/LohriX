#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成仿 iMessage 聊天动画的 SVG（GitHub 个人主页 README 用）。

用法：
    python generate_chat_svg.py              # 生成同目录下的 chat.svg
    python generate_chat_svg.py out.svg      # 指定输出路径

改文案：编辑下面的 MESSAGES。每个子列表是一条气泡，列表里每个字符串是一行。
改配色：编辑 CSS_LIGHT / CSS_DARK。
"""
import sys
import unicodedata
from pathlib import Path

WIDTH = 550
PAD_X = 10
FONT_SIZE = 18
LINE_HEIGHT = 23
BUBBLE_PAD_X = 15
BUBBLE_PAD_TOP = 27          # 第一行文字基线
BUBBLE_MIN_W = 170
BUBBLE_MIN_H = 42
BUBBLE_LINE_STEP = 24
GAP = 6
TYPING_W = 69.728
TYPING_H = 42
TYPING_LEAD = 1.7            # “正在输入”动画时长，之后气泡出现
TYPING_GAP = 0.8             # 气泡出现到下一次“正在输入”的间隔

MESSAGES = [
    ["Hi, I'm ToNight"],
    ["不定型黑色生命体", "正在沉浸式研究硅基生命"],
    ["Welcome to my GitHub 👋"],
]

CSS_LIGHT = """
@keyframes wait{0%{opacity:0}}
@keyframes fade-in-out{0%{opacity:0}25%,90%{opacity:1}}
__MSG_KEYFRAMES__
.bubble{fill:#e9e9eb}
.dot{fill:#999}
text{fill:#242424;font-size:__FONT_SIZE__px;font-family:'Inter','PingFang SC','Hiragino Sans GB','Microsoft YaHei','Noto Sans SC',sans-serif;letter-spacing:-.02em}
__TYPING_RULES__
__MSG_RULES__
@media (prefers-color-scheme:dark){
  .bubble{fill:#2c2c2e}
  .dot{fill:#8e8e93}
  text{fill:#e8e8ed}
}
""".strip()

TYPING_GROUP = (
    '<g class="typing-{i}" transform="translate({px}, {y})">'
    '<rect width="{w}" height="{h}" x="8.272" class="bubble" rx="20.977"/>'
    '<circle cx="13.591" cy="33.091" r="7.682" class="bubble"/>'
    '<circle cx="3.545" cy="41.955" r="3.545" class="bubble"/>'
    '<circle class="dot" cx="27.478" cy="20.977" r="5.023">'
    '<animate attributeName="opacity" dur="1s" repeatCount="indefinite" values="0.5;1;0.5"/></circle>'
    '<circle class="dot" cx="42.841" cy="20.977" r="5.023">'
    '<animate attributeName="opacity" begin="0.2s" dur="1s" repeatCount="indefinite" values="0.5;1;0.5"/></circle>'
    '<circle class="dot" cx="58.205" cy="20.977" r="5.023">'
    '<animate attributeName="opacity" begin="0.4s" dur="1s" repeatCount="indefinite" values="0.5;1;0.5"/></circle>'
    "</g>"
)


def char_width(ch: str) -> float:
    """粗略估算 18px 字号下的字符宽度，足够让气泡留出舒适边距。"""
    if ch == "\ufe0f":
        return 0
    if unicodedata.east_asian_width(ch) in ("W", "F"):
        return FONT_SIZE
    if ord(ch) >= 0x1F000:
        return FONT_SIZE + 4
    if ch == " ":
        return 5
    if ch in "ilI.,'!|":
        return 5
    if ch in "mwMW":
        return 15
    return 10


def text_width(s: str) -> float:
    return sum(char_width(c) for c in s)


def fmt(x: float) -> str:
    return f"{x:.2f}".rstrip("0").rstrip(".")


def escape(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def build() -> str:
    # 先排版：算出每条气泡的 y、宽、高
    layout = []
    y = 0
    for lines in MESSAGES:
        w = max(BUBBLE_MIN_W, int(text_width(max(lines, key=text_width)) + 32 + 0.999))
        h = BUBBLE_MIN_H + BUBBLE_LINE_STEP * (len(lines) - 1)
        layout.append({"y": y, "w": w, "h": h, "lines": lines})
        y += h + GAP
    height = layout[-1]["y"] + layout[-1]["h"] + 12

    # 时间轴：输入中 -> 气泡出现 -> 下一条输入中
    t = 0.0
    for item in layout:
        item["typing_start"] = t
        item["msg_start"] = t + TYPING_LEAD
        t = item["msg_start"] + TYPING_GAP

    msg_keyframes = "".join(
        f"@keyframes msg-{i}{{0%{{opacity:0;transform:translate(10px,{fmt(item['y'] + 5)}px)}}}}"
        for i, item in enumerate(layout, 1)
    )
    typing_rules = "".join(
        f".typing-{i}{{opacity:0;animation:wait {fmt(item['typing_start'])}s,fade-in-out 1.5s {fmt(item['typing_start'])}s}}"
        for i, item in enumerate(layout, 1)
    )
    msg_rules = "".join(
        f".msg-{i}{{animation:wait {fmt(item['msg_start'])}s,msg-{i} .2s {fmt(item['msg_start'])}s}}"
        for i, item in enumerate(layout, 1)
    )
    css = (
        CSS_LIGHT.replace("__MSG_KEYFRAMES__", msg_keyframes)
        .replace("__FONT_SIZE__", str(FONT_SIZE))
        .replace("__TYPING_RULES__", typing_rules)
        .replace("__MSG_RULES__", msg_rules)
    )

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{fmt(height)}" '
        f'fill="none" viewBox="0 0 {WIDTH} {fmt(height)}" role="img" '
        f'aria-label="ToNight 的聊天动画">',
        "<title>ToNight — 不定型黑色生命体，正在沉浸式研究硅基生命</title>",
        f"<style>{css}</style>",
    ]
    for i, item in enumerate(layout, 1):
        parts.append(
            TYPING_GROUP.format(i=i, px=PAD_X, y=fmt(item["y"]), w=fmt(TYPING_W), h=fmt(TYPING_H))
        )
        texts = "".join(
            f'<text x="{BUBBLE_PAD_X}" y="{BUBBLE_PAD_TOP + LINE_HEIGHT * k}">{escape(line)}</text>'
            for k, line in enumerate(item["lines"])
        )
        parts.append(
            f'<g class="msg-{i}" transform="translate({PAD_X}, {fmt(item["y"])})">'
            f'<rect width="{item["w"]}" height="{fmt(item["h"])}" class="bubble" rx="18.035"/>'
            f"{texts}</g>"
        )
    parts.append("</svg>")
    return "".join(parts)


def main() -> None:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("chat.svg")
    out.write_text(build(), encoding="utf-8")
    print(f"wrote {out} ({out.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
