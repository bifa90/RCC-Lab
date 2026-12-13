#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
sync_mirrors.py — مزامنة مرايا lib/data/*.js مع نظائرها JSON
كل مرآة: window.__RC_FB__['<rel>'] = <json>;
التشغيل بعد أي تعديل على ملفات البيانات:  python3 build/sync_mirrors.py
"""
import json, os, glob

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib", "data")

def main():
    n = 0
    for jp in sorted(glob.glob(os.path.join(DATA, "**", "*.json"), recursive=True)):
        rel = os.path.relpath(jp, DATA).replace(os.sep, "/")
        if rel.startswith("worlds/w"):   # ملفات العوالم بلا مرايا (وفق بنية الحزمة)
            continue
        mp = jp[:-5] + ".js"
        obj = json.load(open(jp, encoding="utf-8"))
        payload = json.dumps(obj, ensure_ascii=False)
        with open(mp, "w", encoding="utf-8") as f:
            f.write("window.__RC_FB__=window.__RC_FB__||{};window.__RC_FB__['%s']=%s;" % (rel, payload))
        n += 1
    print("synced mirrors:", n)

if __name__ == "__main__":
    main()
