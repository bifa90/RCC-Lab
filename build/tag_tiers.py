#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
tag_tiers.py — وسم كل مستوى: أساسي (basic) / متقدم (advanced)
قرار دمج المسارين (الخطوة 6): بدل حجب W5 عن المعماري، يُوسم متقدماً ويراه الجميع.
القاعدة: مستويات W5 = متقدم · كل ما عداه = أساسي · أي tier مُدوَّن يدوياً يُحترم.
يحدّث: lib/data/worlds/w*.json (المصادر) + lib/data/worlds.json (الفهرس المدمج).
آمن للتشغيل المتكرر: لا يغيّر وسماً موجوداً.
"""
import json
import io
import os

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib", "data")
ADV_WORLDS = {"W5"}  # العالم الوحيد خارج خطة المعماري سابقاً — صار موسومة «متقدم»


def tier_for(world_id, level):
    if level.get("tier") in ("basic", "advanced"):
        return level["tier"]
    return "advanced" if world_id in ADV_WORLDS else "basic"


def patch(path, mutate):
    with io.open(path, encoding="utf-8") as f:
        doc = json.load(f)
    changed = mutate(doc)
    if changed:
        with io.open(path, "w", encoding="utf-8") as f:
            json.dump(doc, f, ensure_ascii=False, indent=2)
            f.write("\n")
    return changed


def main():
    n_levels = n_adv = 0
    # 1) المصادر: worlds/w*.json
    wdir = os.path.join(ROOT, "worlds")
    for name in sorted(os.listdir(wdir)):
        if not name.endswith(".json"):
            continue

        def mut(doc, _name=name):
            nonlocal n_levels, n_adv
            ch = False
            for lv in doc.get("levels", []):
                t = tier_for(doc.get("id"), lv)
                if lv.get("tier") != t:
                    lv["tier"] = t
                    ch = True
                n_levels += 1
                if t == "advanced":
                    n_adv += 1
            return ch

        patch(os.path.join(wdir, name), mut)

    # 2) الفهرس المدمج worlds.json: worlds[].levels + levels{}
    def mut_index(doc):
        nonlocal n_levels, n_adv
        ch = False
        n_levels = n_adv = 0  # العدّ من الفهرس (مرجع التطبيق)
        for w in doc.get("worlds", []):
            for lv in w.get("levels", []):
                t = tier_for(w.get("id"), lv)
                if lv.get("tier") != t:
                    lv["tier"] = t
                    ch = True
        for lid, lv in doc.get("levels", {}).items():
            t = tier_for(lv.get("world"), lv)
            if lv.get("tier") != t:
                lv["tier"] = t
                ch = True
            n_levels += 1
            if t == "advanced":
                n_adv += 1
        return ch

    changed = patch(os.path.join(ROOT, "worlds.json"), mut_index)
    print("tag_tiers: %d مستوى (%d متقدم، %d أساسي) — index changed=%s" %
          (n_levels, n_adv, n_levels - n_adv, changed))


if __name__ == "__main__":
    main()
