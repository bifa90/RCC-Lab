#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
enrich_content_v103.py — إثراء المحتوى (قابل للإعادة)
1) تعليل v2: why_options (لماذا كل خيار خاطئ — تصنيف وقائعي) + transferable (قاعدة تنقل)
   لكل أسئلة الاختيار من متعدد ذات الخيارات الرقمية.
2) cmp: حقول مقارنة ACI/EC2 لخطوات الدروس المناسبة.
3) بطاقة «جدول مقارنة الكودين الشامل» في explanations.json (درس L6.3).

التشغيل:  python3 build/enrich_content_v103.py && python3 build/sync_mirrors.py
"""
import json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "lib", "data")

def load(rel):
    with open(os.path.join(DATA, rel), encoding="utf-8") as f:
        return json.load(f)

def save(rel, obj):
    with open(os.path.join(DATA, rel), "w", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False, separators=(",", ":")))

def parse_opt(v):
    try:
        return float(str(v).replace(",", "").replace("٫", "."))
    except Exception:
        return None

# ─── 1) القواعد القابلة للنقل — لكل عائلة معادلة ───
TRANSFER = {
    "I = b·h³ / 12": "عزم القصور للمستطيل = bh³/12 — الارتفاع أسّ 3، فتغيّره يؤثر بقوة أكبر من العرض.",
    "σ = P / A": "الإجهاد = القوة ÷ المساحة — وحّد الوحدات أولًا (kN→N، m→mm) قبل التعويض.",
    "σ = P / A  (بـ MPa و kN و mm²)": "الإجهاد بالـMPa = القوة بالنيوتن ÷ المساحة بالـmm² — توحيد الوحدات هو المفتاح.",
    "M_max = w × L² / 8": "أقصى عزم لحمل موزّع على كمرة بسيطة = wL²/8 — w على وحدة طول واحدة.",
    "D_s = r − 3": "درجات التعيين = عدد ردود الأفعال − 3 (المستوى العام).",
    "F_y = F × sin θ": "المكوّن الرأسي = القوة × جيب الزاوية (بالدرجات).",
    "M = P × L": "العزم = قوة × ذراع — وحّد القوة والطول قبل الضرب.",
    "ΔL = P·L / (A·E)": "الاستطالة = PL/AE — بوحدات متسقة: N · mm · mm² · MPa.",
    "M_O = P₁·a₁ + P₂·a₂": "عزم حول نقطة = مجموع (قوة × ذراعها) — انتبه لاتجاه كل عزم.",
    "T = A_s × f_y  (بالـ kN)": "قوة التسليح = المساحة × إجهاد العائد — الناتج N يُقسَّم على 1000 للـkN.",
    "M_n = M_u / φ": "العزم المقاوم المطلوب = الحمل المضروب ÷ φ — حدد φ من نوع التصميم.",
    "R = √(F_x² + F_y²)": "محصلة القوى = √(Fx² + Fy²) — حوّل المركبات إلى محور واحد أولًا.",
    "ε = ΔL / L": "الانفعال = الاستطالة ÷ الطول الأصلي — كلاهما بالوحدة نفسها.",
    "A_mm² = A_m² × 10⁶": "1 m² = 10⁶ mm² — انتبه للأسّ عند التحويل.",
    "M_max = P × L / 4": "أقصى عزم بحمل مركزي على كمرة بسيطة = PL/4.",
    "m + r = 2j": "معادلة تعيين الجمالون: الأعضاء + ردود الأفعال = ضعف عدد المفاصل.",
    "N = w × L / 2": "رد الفعل عند المسند = نصف الحمل الموزّع الكلي (wL/2).",
    "K = I / L  (قساوة نسبية)": "القساوة النسبية = I/L — كلما قلّ البحر زادت القساوة.",
    "P = f'c × A": "قدرة الضغط = المقاومة × المساحة — بوحدات متسقة.",
    "ε_y = f_y / E_s": "انفعال العائد = إجهاد العائد ÷ مرونة الفولاذ (200000 MPa).",
    "M_n2 = A_s′·f_y·(d − d′)  (kN·m)": "مساهمة التسليح المضغوط = As′·fy·(d−d′) — حوّل الناتج إلى kN·m.",
    "نسبة الطول = L_d / d_b": "نسبة طول التماسك = الطول ÷ قطر السيخ — كلاهما mm.",
    "L_cut = L_span + 2 × a_anchor": "طول القطع = البحر + مثناتا الطرفين — كل الأبعاد بالوحدة نفسها.",
    "E_d = 1.35·G + 1.5·Q": "تركيب Eurocode 2 الأساسي: 1.35 للحمل الميت + 1.5 للحمل الحي.",
    "L_mm = L_m × 1000": "1 m = 1000 mm — التحويل الأساسي في كل مسائل الأبعاد.",
    "L_drawn = L_real / scale": "الرسم = الحقيقي ÷ المقياس — مثال 1:100 تعني القسمة على 100.",
    "R_B = P × a / L": "رد الفعل = الحمل × ذراعه المقابل ÷ البحر (التوزيع حسب المسافة).",
    "V_max = w × L / 2": "أقصى قص لحمل موزّع = wL/2 عند المسند.",
    "τ = V / A": "إجهاد القص = القوة القصية ÷ المساحة.",
    "A = π D² / 4": "مساحة الدائرة = πD²/4 — بالـmm تعطي mm² مباشرة.",
    "A = b × h": "مساحة المستطيل = العرض × الارتفاع — وحّد الأبعاد قبل الضرب.",
    "h_min = L / 20": "أقل سماكة بلاطة مسطحة = البحر ÷ 20 — حوّل m إلى mm أولًا.",
    "Ec = 4700 × √f'c  (النتيجة بالـ GPa)": "Ec = 4700√f'c بالـMPa — يُقسَّم على 1000 للنتيجة بالـGPa.",
    "وزن السيخ = d_b² / 162  (kg/m)": "وزن السيخ kg/m = d²/162 — القطر بالملليمتر مباشرة.",
    "δ = P·L³ / (48·E·I)": "انحراف وسط البحر بحمل مركزي = PL³/48EI — وحّد القوة N والطول mm.",
}

# ─── تصنيف وقائعي للخيارات الخاطئة ───
def why_label(vo, vc):
    if vo == vc:
        return None
    if vc == 0:
        return "قيمة لا تتسق مع العلاقة الحاكمة."
    if abs(vo + vc) <= 0.02 * abs(vc):
        return "نفس المقدار بإشارة معاكسة — اتجاه أو إشارة خاطئة."
    r = vo / vc

    def near(target, rel=0.02):
        return abs(r - target) <= rel * abs(target)
    if near(1000):
        return "أكبر بنحو 1000 مرة — خطأ تحويل وحدة (نُسي ×1000 مثل kN→N أو m→mm)."
    if near(0.001):
        return "أصغر بنحو 1000 مرة — خطأ تحويل وحدة عكسي (نُسي ÷1000)."
    if near(100, 0.03):
        return "أكبر بنحو 100 مرة — خطأ تحويل وحدة (مثل cm²↔mm²)."
    if near(0.01, 0.03):
        return "أصغر بنحو 100 مرة — خطأ تحويل وحدة عكسي."
    if vo == 0:
        return "صفر — تحقّق من التعويض في العلاقة الحاكمة."
    if r > 1.05 or r < 0.95:
        pct = abs(r - 1) * 100
        if pct < 400:
            side = "أكبر" if r > 1 else "أصغر"
            return f"{side} من القيمة الصحيحة بنحو {pct:.0f}% — لا يحقق العلاقة الحاكمة."
        side = "أكبر" if r > 1 else "أصغر"
        return f"{side} بكثير من القيمة الصحيحة — لا يحقق العلاقة الحاكمة."
    return "قريب من الصحيح لكنه لا يحقق العلاقة الحاكمة بدقة — أعد الحساب من المعطيات."

def enrich_questions():
    n_why = n_tr = 0
    for rel in ["questions.json"] + ["questions/w%d.json" % i for i in range(7)]:
        obj = load(rel)
        for lvl, qs in obj.items():
            for q in qs:
                ex = q.setdefault("explanation", {})
                if q.get("type") == "mcq" and q.get("options"):
                    opts = q["options"]
                    nums = [parse_opt(o) for o in opts]
                    vc = nums[q["correct"]] if q["correct"] < len(nums) else None
                    if vc is not None and all(x is not None for x in nums):
                        arr = []
                        for i, vo in enumerate(nums):
                            if i == q["correct"]:
                                arr.append("")
                            else:
                                arr.append(why_label(vo, vc) or "")
                        ex["why_options"] = arr
                        n_why += 1
                eq = (q.get("extra") or {}).get("eq", "")
                if eq in TRANSFER and not ex.get("transferable"):
                    ex["transferable"] = TRANSFER[eq]
                    n_tr += 1
        save(rel, obj)
    return n_why, n_tr

# ─── 2) cmp لخطوات الدروس ───
CMP_EDITS = {
    # (level, step index) → cmp — مواقع مطابقة لعناوين الخطوات الفعلية
    ("L4.1", 2): {"aci": "f'c على أسطوانة 150×300 mm (ACI 318 §26.12)", "ec2": "fck على أسطوانة — والمكعب fck,cube ≈ 1.25 fck (EN 1992-1-1 §3.1)", "note": "المقارنة عند تحديد مقاومة الخرسانة من الاختبار."},
    ("L4.3", 1): {"aci": "U = 1.2D + 1.6L (ACI 318 §5.3)", "ec2": "Ed = 1.35G + 1.5Q (EN 1992-1-1 §6.4.3)", "note": "تركيب الحد الأقصى الأساسي في كل كود."},
    ("L4.3", 3): {"aci": "φ للخنادق 0.9 · للأعمدة 0.65–0.75 (تخفيض المقاومة)", "ec2": "γc = 1.5 · γs = 1.15 · αcc (معاملات جزئية على المواد)", "note": "طريقتان لهدف واحد: هامش أمان ضد عدم اليقين."},
    ("L4.4", 1): {"aci": "الغطاء: جداول 318.6.4 (20 mm نموذجيًا)", "ec2": "cmin = max(db، 20 mm) + زيادة فئات التعرض (§4.4)", "note": "الغطاء يحمي التسليح من التآكل والنار."},
    ("L5.2", 1): {"aci": "Vc = 0.17λ√f'c·bw·d (§22.5.5)", "ec2": "VRd,c = [0.12k(100ρfck)^(1/3)]·bw·d (§6.2.2)", "note": "فلسفة واحدة: الخرسانة تقاوم جزءًا والحلقات الباقي."},
    ("L5.4", 2): {"aci": "تسليح الأعمدة بين 1% و 8% (§10.6.1)", "ec2": "بين 2% و 4% مُوصى به (§9.5.3)", "note": "حدود كثافة التسليح في العمود."},
    ("L6.1", 1): {"aci": "ld = (fy·ψt·ψe·ψs·λ / 2.1λ√f'c)·db (Eq. 25.4.2.3)", "ec2": "lb,rqd = (φ/4)·σsd/fbd ثم معاملات تصحيح (§8.4.3)", "note": "طول التماسك يضمن نقل القوة من الحديد إلى الخرسانة."},
}

def enrich_lessons():
    les = load("lessons.json")
    n = 0
    for (lvl, idx), cmp_ in CMP_EDITS.items():
        steps = les.get(lvl) or []
        if idx < len(steps):
            steps[idx]["cmp"] = cmp_
            n += 1
    save("lessons.json", les)
    return n

# ─── 3) بطاقة جدول المقارنة الشامل ───
def add_compare_card():
    E = load("explanations.json")
    E["X_CODE_COMPARE"] = {
        "title": "جدول مقارنة ACI 318 ↔ Eurocode 2 الشامل",
        "body": "سبع نقاط يختلف فيها الكودان عمليًا — تُطبَّق عند كل تصميم. الفروق لا تغيّر المبدأ، بل معاملات الأمان وطرق التعبير عنها.",
        "steps": [
            "تركيبات الأحمال: U = 1.2D + 1.6L ↔ Ed = 1.35G + 1.5Q.",
            "تخفيض المقاومة: φ (0.9 للخنادق · 0.65–0.75 للأعمدة) ↔ γc = 1.5 · γs = 1.15 · αcc.",
            "مقاومة الخرسانة: f'c أسطوانة 150×300 ↔ fck أسطوانة (المكعب fck,cube ≈ 1.25 fck).",
            "الغطاء: جداول 318.6.4 ↔ cmin = max(db، 20 mm) + فئات التعرض.",
            "طول التماسك: Eq. 25.4.2.3 (ψt·ψe·ψs·λ) ↔ §8.4.3 (25·α1·α2/…).",
            "الحد الأدنى للتسليح: ρmin = √f'c/(4fy) ≥ 1.4/fy ↔ 0.26·fctm/fyk.",
            "كثافة تسليح الأعمدة: 1%–8% ↔ 2%–4% (مُوصى به).",
        ],
        "ref": "ACI 318-19 · EN 1992-1-1",
        "lesson": "L6.3",
    }
    save("explanations.json", E)
    return 1

def main():
    w, t = enrich_questions()
    n = enrich_lessons()
    c = add_compare_card()
    print("why_options=%d transferable=%d cmp_steps=%d card=%d" % (w, t, n, c))

if __name__ == "__main__":
    main()
