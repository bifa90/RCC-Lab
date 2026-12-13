#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
rebadge_icons.py — تحويل أيقونات الشارات من إيموجي إلى معرفات SVG (قابل للإعادة)
المصدر: باقة ICONS في index.html — النمط Swiss (خط 1.8 · currentColor).

التشغيل:  python3 build/rebadge_icons.py && python3 build/sync_mirrors.py
"""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "lib", "data")

EMOJI_TO_ICON = {
    "🏁": "flag", "🎯": "target", "⚡": "bolt", "🔁": "refresh", "✍️": "pen",
    "🥇": "medal", "🥈": "medal", "🥉": "medal", "🏅": "medal", "🎖️": "medal",
    "🧗": "mountain", "🌋": "mountain", "💯": "check-badge", "🔎": "search",
    "🎼": "wave", "📅": "calendar", "🌟": "star", "⭐": "star", "🔥": "flame",
    "💥": "burst", "📚": "book", "⏱️": "clock", "🏆": "trophy", "💎": "gem",
    "✨": "spark", "💫": "orbit", "🏵️": "seal", "🏗️": "beam", "🚀": "rocket",
    "🌱": "seed", "📖": "book-open", "🗺️": "map", "🌍": "globe",
    "🏛️": "building", "🏢": "building", "🧮": "calc", "📐": "ruler",
    "🎓": "cap", "🛡️": "shield", "🔒": "lock",
}

def main():
    p = os.path.join(DATA, "badges.json")
    d = json.load(open(p, encoding="utf-8"))
    changed = 0
    for b in d:
        ic = b.get("icon", "")
        if ic in EMOJI_TO_ICON:
            b["icon"] = EMOJI_TO_ICON[ic]
            changed += 1
        elif len(ic) > 2 and any(ord(ch) > 0x2300 for ch in ic):
            print("  غير مُعيَّن:", b["id"], repr(ic))
    json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("badges converted:", changed, "/", len(d))

if __name__ == "__main__":
    main()
