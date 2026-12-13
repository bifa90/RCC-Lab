#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
qgen.py — مولّد أسئلة الدروس (الخطوة 7 · التعميق المنهجي)
=============================================================
مواصفة «تعليل v2» + حدود min/max من القيم المعروضة (3–4 أرقام معنوية).

الاستخدام:
    import qgen; b = qgen.Bank(); b.add(...); b.merge('L3.5'); b.write()
أو:  python3 build/qgen.py verify   ← تدقيق كل البنك (schema + حدود + تكرار)

القواعد المطبّقة (CURRICULUM-PLAN):
  L1 التعليل أولاً: لا سؤال بلا why_correct/principle/common_mistake/transferable.
  L4 حدود صريحة: numeric يحمل min/max محسوبين من القيم المعروضة، tol افتراضي 3%.
  L6 دقّة المعطيات: كل رقم مطبوع ≥ 3 أرقام معنوية.
  mcq: why_options إلزامي — لكل خيار سبب خصوصي.
  tf/numeric: why_wrong_paths بدل why_options.
"""
import json, os, re, math

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "lib", "data")
QFILE = os.path.join(DATA, "questions.json")
SHARD = os.path.join(DATA, "questions")

XP = {"numeric": 15, "mcq": 10, "tf": 5}


# ─────────────── أدوات الأرقام والحدود ───────────────
def sf(x, n=3):
    """تقريب إلى n أرقام معنوية مع إبقاء الكسر النظيف نظيفاً."""
    if x == 0:
        return 0.0
    from math import floor, log10
    d = n - 1 - int(floor(log10(abs(x))))
    r = round(x, d)
    return int(r) if r == int(r) and abs(r) < 1e12 else r


def bounds(ans, tol=0.03):
    """min/max من الإجابة المعروضة (±tol)، مع تقريب أنيق للحدود."""
    lo, hi = ans * (1 - tol), ans * (1 + tol)
    if ans == 0:
        return 0.0, 0.0
    return sf(lo, 3), sf(hi, 3)


def norm_q(s):
    return re.sub(r"[\s·؟?.,،:؛;()\-×÷=]+", "", str(s))


# ─────────────── بناء التعليل v2 ───────────────
def expl_numeric(eq, givens, var, val, unit, principle_desc, mistake, transferable,
                 reference, lesson, wrong_paths=None):
    u = (" " + unit) if unit else ""
    e = {
        "why_correct": "لأن التعويض المباشر في العلاقة %s بالقيم المعطاة (%s) يعطي %s = %s%s."
                        % (eq, givens, var, val, u),
        "principle": "العلاقة الحاكمة: %s — %s" % (eq, principle_desc),
        "common_mistake": mistake,
        "reference": reference,
        "lesson_link": lesson,
    }
    if wrong_paths:
        e["why_wrong_paths"] = wrong_paths
    e["transferable"] = transferable
    return e


def expl_mcq(eq, givens, var, val, unit, principle_desc, mistake, transferable,
             reference, lesson, why_options):
    e = expl_numeric(eq, givens, var, val, unit, principle_desc, mistake,
                     transferable, reference, lesson)
    e["why_options"] = why_options
    return e


def expl_tf(why, principle_desc, mistake, transferable, reference, lesson, wrong_paths=None):
    e = {
        "why_correct": why,
        "principle": principle_desc,
        "common_mistake": mistake,
        "reference": reference,
        "lesson_link": lesson,
        "transferable": transferable,
    }
    if wrong_paths:
        e["why_wrong_paths"] = wrong_paths
    return e


# ─────────────── البنك ───────────────
class Bank:
    def __init__(self):
        self.items = {}

    def add(self, q):
        lid = q["level"]
        self.items.setdefault(lid, [])
        self.items[lid].append(q)

    # — مصانع الأسئلة —
    def numeric(self, level, n, diff, q, correct, unit, eq, ans_text, expl, tol=0.03):
        lo, hi = bounds(correct, tol)
        self.add({
            "id": "%s-Q%02d" % (level, n), "level": level, "type": "numeric",
            "diff": diff, "q": q, "correct": float(correct), "xp": XP["numeric"],
            "unit": unit, "explanation": expl,
            "extra": {"tol": abs(correct) * tol, "eq": eq, "ans_text": ans_text,
                      "min": lo, "max": hi, "tol_mode": "range"},
        })

    def mcq(self, level, n, diff, q, options, correct_idx, unit, eq, ans_text, expl):
        self.add({
            "id": "%s-Q%02d" % (level, n), "level": level, "type": "mcq",
            "diff": diff, "q": q, "correct": correct_idx, "xp": XP["mcq"],
            "unit": unit, "explanation": expl, "options": list(options),
            "extra": {"eq": eq, "ans_text": ans_text},
        })

    def tf(self, level, n, diff, q, is_true, expl):
        self.add({
            "id": "%s-Q%02d" % (level, n), "level": level, "type": "tf",
            "diff": diff, "q": q, "correct": 0 if is_true else 1, "xp": XP["tf"],
            "unit": "", "explanation": expl,
            "extra": {"eq": "", "ans_text": ("صح" if is_true else "خطأ")},
        })

    # — الدمج والكتابة —
    def merge(self, level):
        """استبدال أسئلة level في questions.json + شظية العالم (idempotent)."""
        new = self.items[level]
        doc = _load(QFILE)
        doc[level] = new
        _dump(QFILE, doc)
        w = "W" + level[1]
        sp = os.path.join(SHARD, w.lower() + ".json")
        sd = _load(sp) if os.path.exists(sp) else {}
        sd[level] = new
        _dump(sp, sd)
        return len(new)


def _load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def _dump(p, doc):
    with open(p, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, separators=(",", ":"))


# ─────────────── التدقيق (verify) ───────────────
def verify(strict=None):
    """تدقيق البنك. strict = مجموعة مستويات تُطالب بمواصفة v2 كاملة (المُولَّدة)؛
    ما عداها (legacy) يُفحص ويُبلَّغ عنه دون رفض — يُعالج عند هجرة كل مستوى."""
    doc = _load(QFILE)
    strict = strict or set()
    errs, warns, seen_ids, seen_q = [], [], set(), set()
    n_mcq = n_num = n_tf = 0
    for lid, arr in doc.items():
        strict_here = lid in strict
        if lid in ("L3.5", "L3.6"):
            if len(arr) != 40:
                errs.append("%s: %d سؤال (المطلوب 40)" % (lid, len(arr)))
        for x in arr:
            qid = x.get("id", "")
            sink = errs if strict_here else warns
            if qid in seen_ids:
                errs.append("معرّف مكرر: " + qid)
            seen_ids.add(qid)
            k = norm_q(x.get("q", ""))
            if k in seen_q:
                sink.append("نص سؤال مكرر: " + qid)
            seen_q.add(k)
            e = x.get("explanation") or {}
            for f in ("why_correct", "principle", "common_mistake", "transferable"):
                if not e.get(f):
                    sink.append("%s: تعليل ناقص %s" % (qid, f))
            t = x.get("type")
            if t == "numeric":
                n_num += 1
                ex = x.get("extra") or {}
                lo, hi, c = ex.get("min"), ex.get("max"), x.get("correct")
                if lo is None or hi is None:
                    sink.append("%s: numeric بلا min/max" % qid)
                elif not (lo <= c <= hi):
                    errs.append("%s: الإجابة خارج الحدود" % qid)
            elif t == "mcq":
                n_mcq += 1
                opts = x.get("options") or []
                wo = (e.get("why_options") or [])
                if len(wo) != len(opts):
                    sink.append("%s: why_options لا يطابق الخيارات" % qid)
                elif any(not s for i, s in enumerate(wo) if i != x.get("correct")):
                    sink.append("%s: خيار بلا سبب" % qid)
            elif t == "tf":
                n_tf += 1
    # الشظايا = المجمّع
    for name in sorted(os.listdir(SHARD)):
        if not name.endswith(".json"):
            continue
        sd = _load(os.path.join(SHARD, name))
        for lid, arr in sd.items():
            if doc.get(lid) != arr:
                errs.append("الشظية %s تختلف عن المجمّع عند %s" % (name, lid))
    return errs, n_num, n_mcq, n_tf, warns


if __name__ == "__main__":
    import sys
    errs, n1, n2, n3, warns = verify(strict={"L3.5", "L3.6"})
    print("verify: numeric=%d mcq=%d tf=%d — %d خطأ (صارم) · %d تنبيه legacy" % (n1, n2, n3, len(errs), len(warns)))
    for e in errs[:40]:
        print("  -", e)
    sys.exit(1 if errs else 0)
