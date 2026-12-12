#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
migrate_v103.py — هجرة بيانات 1.0.3 (قابلة للإعادة)
1) إصلاح 3 إجابات غير قابلة للوصول (L0.4-Q34 · L2.4-Q31 · L0.4-Q07)
2) استبدال 13 سؤالًا مكررًا ببدائل مختلفة القيم
3) توليد حدود الإجابة extra.min/max لكل سؤال رقمي (±3% — بلا أرضية مطلقة)
4) إعادة كتابة JSON (مضغوط) + مزامنة مرايا .js

التشغيل:  python3 build/migrate_v103.py
"""
import json, glob, os, sys, copy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "lib", "data")
BAND_RATIO = 0.03          # نطاق القبول ±3%
BAND_ZERO = 0.5            # لصفر معلن
MIN_SIG_OK = 0.0           # (احتياطي)

def dumps(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))

def dumps_mirror(obj):
    return json.dumps(obj, ensure_ascii=False)

def why(eq, givens, ans):
    return f"لأن التعويض المباشر في العلاقة {eq} بالقيم المعطاة ({givens}) يعطي {ans}."

# ─────────────────────────────────────────────
# إصلاحات الأخطاء الثلاثة (حقول محددة فقط)
# ─────────────────────────────────────────────
FIXES = {
    # كان ε = 0.00012 مقرَّبًا (الحقيقي ≈ 0.000116) → إجابة غير قابلة للوصول
    "L0.4-Q34": {
        "q": "احسب قيمة L علمًا بأن: ΔL = 0.5 mm  ·  ε = 0.000116 mm/mm. (أدخل الرقم فقط بوحدة mm)",
        "correct": 4310.0,
        "explanation.why_correct": why("ε = ΔL / L", "ΔL = 0.5 mm  ·  ε = 0.000116 mm/mm", "L = 4310 mm"),
        "extra.ans_text": "L = 4310 mm",
    },
    # كان δ = 0.11 مقرَّبًا → I المحسوب خارج النطاق
    "L2.4-Q31": {
        "q": "احسب قيمة I علمًا بأن: P = 62 kN  ·  L = 5200 mm  ·  δ = 0.1064 mm. (أدخل الرقم فقط بوحدة mm⁴)",
        "correct": 8535000000.0,
        "explanation.why_correct": why("δ = P·L³ / (48·E·I)", "P = 62 kN  ·  L = 5200 mm  ·  δ = 0.1064 mm", "I = 8535000000 mm⁴"),
        "extra.ans_text": "I = 8535000000 mm⁴",
    },
    # كان ε = 7.143e-5 مقابل خيار 7e-5 (خيار مقرَّب) → قيم تُعطي الإجابة بالضبط
    "L0.4-Q07": {
        "q": "ما قيمة ε إذا كان: ΔL = 0.42 mm  ·  L = 6000 mm؟ (الوحدة: mm/mm)",
        "explanation.why_correct": why("ε = ΔL / L", "ΔL = 0.42 mm  ·  L = 6000 mm", "ε = 0.00007 mm/mm"),
    },
}

# ─────────────────────────────────────────────
# بدائل التكرارات الـ13 (تُستبدل النسخة اللاحقة)
# ─────────────────────────────────────────────
REPLACE = {
    "L0.2-Q24": {  # A = πD²/4 — كان نسخة L0.2-Q05
        "q": "ما قيمة A إذا كان: D = 25 mm؟ (الوحدة: mm²)",
        "correct": 0,
        "options": ["490.9", "4910", "392.5", "0.49"],
        "explanation.why_correct": why("A = π D² / 4", "D = 25 mm", "A = 490.9 mm²"),
        "extra.ans_text": "A = 490.9 mm²",
    },
    "L0.2-Q28": {  # A = b×h — كان نسخة L0.2-Q11
        "q": "احسب قيمة A علمًا بأن: b = 350 mm  ·  h = 620 mm. (أدخل الرقم فقط بوحدة mm²)",
        "correct": 217000.0,
        "explanation.why_correct": why("A = b × h", "b = 350 mm  ·  h = 620 mm", "A = 217000 mm²"),
        "extra.ans_text": "A = 217000 mm²",
    },
    "L0.2-Q36": {  # D من A — كان نسخة L0.2-Q20
        "q": "احسب قيمة D علمًا بأن: A = 201 mm². (أدخل الرقم فقط بوحدة mm)",
        "correct": 16.0,
        "explanation.why_correct": why("A = π D² / 4", "A = 201 mm²", "D = 16 mm"),
        "extra.ans_text": "D = 16 mm",
    },
    "L2.4-Q37": {  # ترتيب — كان نسخة L2.4-Q18 (تغيّر المفهوم: الحمل بدل الطول)
        "q": "رتّب انحراف كمرة بسيطة من الأصغر إلى الأكبر عند تضاعف الحمل المركزي (نفس المقطع والبحر):",
        "options": ["الحمل 3P", "الحمل 2P", "الحمل P"],
    },
    "L3.1-Q29": {  # Ds = r−3 — كان نسخة L3.1-Q03
        "q": "ما قيمة D_s إذا كان: r = 6 ردّ؟ (الوحدة: درجة)",
        "correct": 0,
        "options": ["3", "3000", "2.5", "0.03"],
        "explanation.why_correct": why("D_s = r − 3", "r = 6 ردّ", "D_s = 3 درجة"),
        "extra.ans_text": "D_s = 3 درجة",
    },
    "L3.1-Q13": {  # كان نسخة L3.1-Q06
        "q": "احسب قيمة D_s علمًا بأن: r = 9 ردّ. (أدخل الرقم فقط بوحدة درجة)",
        "correct": 6.0,
        "explanation.why_correct": why("D_s = r − 3", "r = 9 ردّ", "D_s = 6 درجة"),
        "extra.ans_text": "D_s = 6 درجة",
    },
    "L3.1-Q14": {  # كان نسخة ثانية من L3.1-Q11
        "q": "ما قيمة D_s إذا كان: r = 4 ردّ؟ (الوحدة: درجة)",
        "correct": 0,
        "options": ["1", "1000", "0.75", "0.01"],
        "explanation.why_correct": why("D_s = r − 3", "r = 4 ردّ", "D_s = 1 درجة"),
        "extra.ans_text": "D_s = 1 درجة",
    },
    "L3.1-Q28": {  # كان نسخة ثالثة من L3.1-Q11
        "q": "ما قيمة D_s إذا كان: r = 10 ردّ؟ (الوحدة: درجة)",
        "correct": 0,
        "options": ["7", "7000", "8.25", "0.07"],
        "explanation.why_correct": why("D_s = r − 3", "r = 10 ردّ", "D_s = 7 درجات"),
        "extra.ans_text": "D_s = 7 درجات",
    },
    "L3.1-Q32": {  # كان نسخة L3.1-Q18
        "q": "احسب قيمة r علمًا بأن: D_s = 2 درجة. (أدخل الرقم فقط بوحدة ردّ)",
        "correct": 5.0,
        "explanation.why_correct": why("D_s = r − 3", "D_s = 2 درجة", "r = 5 ردّ"),
        "extra.ans_text": "r = 5 ردّ",
    },
    "L4.1-Q11": {  # Ec = 4700√f'c — كان نسخة L4.1-Q07 (f'c = 49 → 32.9 بالضبط)
        "q": "ما قيمة E_c إذا كان: f'c = 49 MPa؟ (الوحدة: GPa)",
        "correct": 0,
        "options": ["32.9", "0.033", "32900", "26.6"],
        "explanation.why_correct": why("Ec = 4700 × √f'c  (النتيجة بالـ GPa)", "f'c = 49 MPa", "E_c = 32.9 GPa"),
        "extra.ans_text": "E_c = 32.9 GPa",
    },
    "L4.1-Q31": {  # كان نسخة L4.1-Q16 (Ec = 28.2 → f'c = 36 بالضبط)
        "q": "احسب قيمة f'c علمًا بأن: E_c = 28.2 GPa. (أدخل الرقم فقط بوحدة MPa)",
        "correct": 36.0,
        "explanation.why_correct": why("Ec = 4700 × √f'c  (النتيجة بالـ GPa)", "E_c = 28.2 GPa", "f'c = 36 MPa"),
        "extra.ans_text": "f'c = 36 MPa",
    },
    "L5.3-Q31": {  # h = L/20 — كان نسخة L5.3-Q28
        "q": "احسب قيمة h علمًا بأن: L = 3.6 m. (أدخل الرقم فقط بوحدة mm)",
        "correct": 180.0,
        "explanation.why_correct": why("h_min = L / 20", "L = 3.6 m", "h = 180 mm"),
        "extra.ans_text": "h = 180 mm",
    },
    "L6.2-Q05": {  # وزن d²/162 — كان نسخة L6.2-Q02
        "q": "ما قيمة وزن/م إذا كان: d_b = 20 mm؟ (الوحدة: kg/m)",
        "correct": 0,
        "options": ["2.47", "247", "1.98", "0.25"],
        "explanation.why_correct": why("وزن السيخ = d_b² / 162  (kg/m)", "d_b = 20 mm", "وزن/م = 2.47 kg/m"),
        "extra.ans_text": "وزن/م = 2.47 kg/m",
    },
}

def apply_patch(q, spec):
    for k, v in spec.items():
        if k.startswith("explanation."):
            q.setdefault("explanation", {})[k.split(".", 1)[1]] = v
        elif k.startswith("extra."):
            q.setdefault("extra", {})[k.split(".", 1)[1]] = v
        else:
            q[k] = v

def band_for(c):
    if c == 0:
        return BAND_ZERO
    return abs(c) * BAND_RATIO

def fix_bounds(q):
    if q.get("type") != "numeric":
        return False
    c = float(q["correct"])
    band = band_for(c)
    ex = q.setdefault("extra", {})
    changed = (ex.get("min") != c - band) or (ex.get("max") != c + band)
    ex["tol"] = band
    ex["min"] = c - band
    ex["max"] = c + band
    ex["tol_mode"] = "range"
    return changed

def process(obj, stats):
    for lvl, qs in obj.items():
        for q in qs:
            qid = q.get("id")
            if qid in FIXES:
                apply_patch(q, FIXES[qid]); stats["fixed"] += 1
            if qid in REPLACE:
                apply_patch(q, REPLACE[qid]); stats["replaced"] += 1
            if fix_bounds(q):
                stats["bounded"] += 1

def sync_mirror(rel, obj):
    path = os.path.join(DATA, rel)
    with open(path, "w", encoding="utf-8") as f:
        f.write(dumps(obj))
    mrel = rel[:-5] + ".js"
    mpath = os.path.join(DATA, mrel)
    with open(mpath, "w", encoding="utf-8") as f:
        f.write("window.__RC_FB__=window.__RC_FB__||{};window.__RC_FB__['%s']=%s;" % (rel, dumps_mirror(obj)))

def main():
    stats = {"fixed": 0, "replaced": 0, "bounded": 0}
    # الملفات المقسّمة w0..w6
    for i in range(7):
        rel = "questions/w%d.json" % i
        with open(os.path.join(DATA, rel), encoding="utf-8") as f:
            obj = json.load(f)
        process(obj, stats)
        sync_mirror(rel, obj)
    # البنك الرئيسي
    with open(os.path.join(DATA, "questions.json"), encoding="utf-8") as f:
        master = json.load(f)
    process(master, stats)
    sync_mirror("questions.json", master)
    print("fixed=%d replaced=%d bounded_numeric=%d" % (stats["fixed"], stats["replaced"], stats["bounded"]))

if __name__ == "__main__":
    main()
