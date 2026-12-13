#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gen_cards.py — توليد بطاقات «دفتر القوانين» (قابل للإعادة)
المصدر: symbols.json (رموز) + خطوات الدروس ذات eq (قوانين) + قواعد النقل.
المخرج: lib/data/cards.json + مرآته.

التشغيل:  python3 build/gen_cards.py && python3 build/sync_mirrors.py
"""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "lib", "data")

def load(rel):
    with open(os.path.join(DATA, rel), encoding="utf-8") as f:
        return json.load(f)

def save(rel, obj):
    with open(os.path.join(DATA, rel), "w", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False, separators=(",", ":")))

# قواعد النقل (نفس عائلات enrich_content_v103) — تُدمج في بطاقات القوانين
TRANSFER_HINTS = {
    "σ = P / A": "وحّد الوحدات أولًا: kN→N، m→mm.",
    "I = b·h³ / 12": "الارتفاع أسّ 3 — تغيّره أقوى من العرض.",
    "M_max = w × L² / 8": "w على وحدة طول واحدة.",
    "ε = ΔL / L": "الطولان بالوحدة نفسها.",
    "A = π D² / 4": "بالـmm تعطي mm² مباشرة.",
    "A = b × h": "وحّد الأبعاد قبل الضرب.",
    "D_s = r − 3": "المستوى العام — درجات التعيين.",
    "h_min = L / 20": "حوّل m إلى mm أولًا.",
    "Ec = 4700 × √f'c  (النتيجة بالـ GPa)": "MPa ÷ 1000 = GPa.",
    "وزن السيخ = d_b² / 162  (kg/m)": "القطر بالملليمتر.",
    "δ = P·L³ / (48·E·I)": "القوة N والطول mm.",
    "M = P × L": "قوة × ذراع — وحّد قبل الضرب.",
    "ΔL = P·L / (A·E)": "N · mm · mm² · MPa.",
    "R = √(F_x² + F_y²)": "حوّل المركبات إلى محور واحد.",
    "ε_y = f_y / E_s": "E_s = 200000 MPa.",
}

def main():
    cards = []
    seen = set()

    # 1) بطاقات الرموز
    for s in load("symbols.json"):
        cid = "S:" + s.get("sym", "")
        if cid in seen:
            continue
        seen.add(cid)
        back = s.get("name", "")
        if s.get("en"):
            back += " (" + s["en"] + ")"
        if s.get("unit"):
            back += " — الوحدة: " + s["unit"]
        if s.get("note"):
            back += ". " + s["note"]
        cards.append({
            "id": cid, "kind": "symbol", "sym": s.get("sym", ""),
            "front": s.get("sym", ""), "back": back,
            "unit": s.get("unit", ""), "lesson": s.get("lesson", ""),
        })

    # 2) بطاقات القوانين من خطوات الدروس
    les = load("lessons.json")
    for lvl in sorted(les.keys()):
        for st in les[lvl]:
            eq = (st.get("eq") or "").strip()
            if not eq or eq in seen:
                continue
            seen.add(eq)
            back = eq
            hint = TRANSFER_HINTS.get(eq)
            if hint:
                back += " — " + hint
            cards.append({
                "id": "L:" + str(len(cards)), "kind": "law", "sym": "",
                "front": (st.get("t") or "قانون") + " — " + lvl,
                "back": back, "eq": eq,
                "unit": "", "lesson": lvl,
            })

    save("cards.json", cards)
    n_sym = sum(1 for c in cards if c["kind"] == "symbol")
    print("cards: %d (symbols=%d laws=%d)" % (len(cards), n_sym, len(cards) - n_sym))

if __name__ == "__main__":
    main()
