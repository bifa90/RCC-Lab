#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Audit v3: token-based formula engine + dimensional verification."""
import json, re, os, math
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
Q = json.load(open(f'{ROOT}/lib/data/questions.json', encoding='utf-8'))

def num(s):
    m = re.search(r'-?\d[\d,]*(?:\.\d+)?', str(s))
    return float(m.group(0).replace(',', '')) if m else float('nan')

USTRIP = '.،،؟?!?:؛'

def canon(val, unit):
    u = (unit or '').strip().rstrip(USTRIP)
    t = {
        'N': (val, 'F'), 'kN': (val * 1e3, 'F'),
        'mm': (val, 'L'), 'm': (val * 1e3, 'L'), 'cm': (val * 10, 'L'),
        'mm²': (val, 'A'), 'mm2': (val, 'A'), 'm²': (val * 1e6, 'A'), 'm2': (val * 1e6, 'A'),
        'cm²': (val * 1e2, 'A'), 'cm2': (val * 1e2, 'A'),
        'MPa': (val, 'P'), 'GPa': (val * 1e3, 'P'), 'kPa': (val * 1e-3, 'P'),
        'N·mm': (val, 'M'), 'N.mm': (val, 'M'), 'N·m': (val * 1e3, 'M'), 'N.m': (val * 1e3, 'M'),
        'kN·m': (val * 1e6, 'M'), 'kN.m': (val * 1e6, 'M'), 'kN·mm': (val * 1e3, 'M'),
        'mm⁴': (val, 'I'), 'mm4': (val, 'I'), 'cm⁴': (val * 1e4, 'I'),
        'N/mm': (val, 'w'), 'kN/m': (val, 'w'), 'kN/mm': (val * 1e3, 'w'),
        'kg/m': (val, 'D'),
        '': (val, '1'),
        'ردّ': (val, 'cnt'), 'ردة': (val, 'cnt'), 'عنصر': (val, 'cnt'), 'عقدة': (val, 'cnt'),
        'درجة': (val, 'deg'), '°': (val, 'deg'),
        '٪': (val, 'pct'), '%': (val, 'pct'),
        'مرة': (val, 'cnt'), 'سيخ': (val, 'cnt'), 'طبقات': (val, 'cnt'), 'طبقه': (val, 'cnt'),
        'دور': (val, 'cnt'), 'أعمدة': (val, 'cnt'), 'كمرة': (val, 'cnt'), 'م': (val * 1e3, 'L'),
    }
    return t.get(u, (val, '?'))

FROM = {
    ('F', 'N'): 1, ('F', 'kN'): 1e-3,
    ('L', 'mm'): 1, ('L', 'm'): 1e-3, ('L', 'cm'): 0.1,
    ('A', 'mm²'): 1, ('A', 'mm2'): 1, ('A', 'm²'): 1e-6, ('A', 'm2'): 1e-6, ('A', 'cm²'): 1e-2,
    ('P', 'MPa'): 1, ('P', 'GPa'): 1e-3, ('P', 'kPa'): 1e3,
    ('M', 'N·mm'): 1, ('M', 'kN·m'): 1e-6, ('M', 'N·m'): 1e-3, ('M', 'kN·mm'): 1e-3,
    ('I', 'mm⁴'): 1, ('I', 'mm4'): 1,
    ('w', 'N/mm'): 1, ('w', 'kN/m'): 1,
    ('1', ''): 1, ('1', '%'): 100, ('1', '٪'): 100,
    ('cnt', ''): 1, ('cnt', 'ردّ'): 1, ('cnt', 'عنصر'): 1, ('cnt', 'عقدة'): 1, ('cnt', 'مرة'): 1,
    ('cnt', 'ردة'): 1, ('cnt', 'سيخ'): 1, ('cnt', 'طبقات'): 1, ('cnt', 'طبقه'): 1,
    ('cnt', 'دور'): 1, ('cnt', 'كمرة'): 1, ('cnt', 'أعمدة'): 1,
    ('deg', 'درجة'): 1, ('deg', ''): 1, ('deg', '°'): 1,
    ('pct', '%'): 1, ('pct', '٪'): 1,
    ('D', 'kg/m'): 1,
}

# name mapping (token-level, longest match done by tokenizer)
ALIAS = {
    "f'c": 'fc', 'ΔL': 'dL', 'δ': 'delta', 'σ': 'sigma', 'τ': 'tau', 'ε': 'eps',
    'φ': 'phi', 'ρ': 'rho', 'ρ_g': 'rhog', 'λ': 'lam', 'ȳ': 'ybar', 'θ': 'theta',
    'M_u': 'Mu', 'M_n': 'Mn', 'M_n2': 'Mn2', 'M_max': 'Mmax', 'M_fixed': 'Mfixed', 'M_O': 'MO',
    'V_u': 'Vu', 'V_c': 'Vc', 'V_s': 'Vs', 'V_max': 'Vmax', 'V(x)': 'Vx',
    'A_s': 'As', 'A_v': 'Av', 'A_st': 'Ast', 'A_g': 'Ag', 'A_s′': 'Asp', "A_s'": 'Asp',
    'A_s,shr': 'Ashr', 'A_trib': 'Atrib', 'A_foot': 'Afoot', 'A₁': 'A1', 'A₂': 'A2',
    'd_b': 'db', 'd_s': 'ds', 'd′': 'dp', 'f_y': 'fy', 'E_s': 'Es', 'E_c': 'Ec',
    'P_cr': 'Pcr', 'P_o': 'Po', 'P_u': 'Pu', 'P_service': 'Pservice', 'P₁': 'P1', 'P₂': 'P2',
    'R_A': 'RA', 'R_B': 'RB', 'F_x': 'Fx', 'F_y': 'Fy',
    'L_d': 'Ld', 'L_span': 'Lspan', 'L_cut': 'Lcut', 'L_splice': 'Lsplice',
    'L_drawn': 'Ldrawn', 'L_real': 'Lreal', 'a_anchor': 'aanchor',
    'D_s': 'Ds', 'b_E': 'bE', 'h_min': 'hmin', 'q_u': 'qu', 'q_all': 'qall',
    'w_u': 'wu', 'w_beam': 'wbeam', 'f_r': 'fr', 'f_cd': 'fcd', 'f_ck': 'fck',
    'f_cube': 'fcube', 'f_cyl': 'fcyl', 'ε_y': 'epsy', 'a₁': 'a1', 'a₂': 'a2',
    'y₁': 'y1', 'y₂': 'y2', 'R_n': 'Rn', 'b_o': 'bo', 'n_floors': 'nfloors',
    'E_d': 'Ed', 'P_kN': 'PkN', 'P_N': 'PN', 'L_m': 'Lm', 'L_mm': 'Lmm',
    'A_m²': 'Am2', 'A_mm²': 'Amm2', 'A_m2': 'Am2', 'A_mm2': 'Amm2',
}
TOK = re.compile(r"[A-Za-z_\u0100-\u024F\u0370-\u03ff'\u2081\u2082\u2083][A-Za-z0-9_\u0100-\u024F\u0370-\u03ff\u2081\u2082\u2083′,']*|[\u0600-\u06FF]+")
PHMAP = {}
PHRASES = [('V(x)', 'Vx'), ('المساحة بالمتر²', 'Am2'), ('المساحة بالملم²', 'Amm2'),
           ('المسافة الأفقية', 'dx'), ('المسافة', 'dx'), ('الكتلة بالكيلوجرام', 'm'),
           ('الوزن بالنيوتن', 'Ww'), ('المساحة بالمتر المربع', 'Am2'), ('المساحة بالملم المربع', 'Amm2'),
           ('القوة بالكيلونيوتن', 'PkN'), ('القوة بالنوتن', 'PN'), ('الطول بالمتر', 'Lm'), ('الطول بالملم', 'Lmm'),
           ('مساحة التأثير', 'Atrib'), ('مساحة القاعدة', 'Afoot'),
           ('وزن السيخ', 'wbar'), ('نسبة الطول', 'ratio'), ('فرق المنسوب', 'dh'),
           ('المسافة الأفقية', 'dx'), ('الطول المرسوم', 'Ldrawn'), ('الطول الحقيقي', 'Lreal'),
           ('وزن/م', 'wbar'), ('المقياس', 'scale'), ('ميل', 'slope'),
           ('القوة بالكيلونيوتن', 'PkN'), ('القوة بالنوتن', 'PN'),
           ('الطول بالمتر', 'Lm'), ('الطول بالملم', 'Lmm'),
           ('المساحة بالمتر المربع', 'Am2'), ('المساحة بالملم المربع', 'Amm2')]

for _a, _b in PHRASES:
    PHMAP.setdefault(_a, _b)

def token_map(tok):
    if tok in ALIAS: return ALIAS[tok]
    if re.match(r'^[A-Za-z_][A-Za-z0-9_]*$', tok): return tok
    if tok in ('π',): return 'pi'
    # any other non-ascii ident → safe name
    return 'v_' + ''.join(f'{ord(ch):x}' for ch in tok)

def prepare(expr):
    """turn formula text into python expression"""
    out = []
    i = 0
    s = expr.strip()
    prev_kind = None
    while i < len(s):
        ch = s[i]
        if ch.isspace(): i += 1; continue
        m = TOK.match(s, i)
        if m:
            tok = m.group(0); i = m.end()
            if tok in ('sin', 'cos', 'tan'):
                # wrap next atom
                out.append(tok + '(')
                # next: parenthesized group or single token
                while i < len(s) and s[i].isspace(): i += 1
                if i < len(s) and s[i] == '(':
                    depth = 0; j = i
                    while j < len(s):
                        if s[j] == '(': depth += 1
                        elif s[j] == ')':
                            depth -= 1
                            if depth == 0: break
                        j += 1
                    out.append(prepare(s[i+1:j])); i = j + 1
                else:
                    m2 = TOK.match(s, i)
                    out.append(token_map(m2.group(0))); i = m2.end()
                out.append(')')
                prev_kind = 'atom'; continue
            if prev_kind == 'atom': out.append('*')
            out.append(token_map(tok))
            prev_kind = 'atom'; continue
        if ch == '√':
            i += 1
            while i < len(s) and s[i].isspace(): i += 1
            if i < len(s) and s[i] == '(':
                depth = 0; j = i
                while j < len(s):
                    if s[j] == '(': depth += 1
                    elif s[j] == ')':
                        depth -= 1
                        if depth == 0: break
                    j += 1
                out.append('sqrt(' + prepare(s[i+1:j]) + ')'); i = j + 1
            else:
                m2 = TOK.match(s, i)
                if prev_kind == 'atom': out.append('*')
                out.append('sqrt(' + token_map(m2.group(0)) + ')'); i = m2.end()
            prev_kind = 'atom'; continue
        if ch == 'π':
            if prev_kind == 'atom': out.append('*')
            out.append('pi'); i += 1; prev_kind = 'atom'; continue
        if ch == '²': out.append('**2'); i += 1; prev_kind = 'op'; continue
        if ch == '³': out.append('**3'); i += 1; prev_kind = 'op'; continue
        if ch == '⁴': out.append('**4'); i += 1; prev_kind = 'op'; continue
        if ch in '×·': ch = '*'
        if ch in '−–—': ch = '-'
        if ch.isdigit() or ch == '.':
            j = i
            while j < len(s) and (s[j].isdigit() or s[j] in '.,'): j += 1
            numtxt = s[i:j].replace(',', '')
            if prev_kind == 'atom': out.append('*')
            out.append(numtxt); i = j; prev_kind = 'atom'; continue
        if ch == '(':
            if prev_kind == 'atom': out.append('*')
            out.append('('); i += 1; prev_kind = None; continue
        out.append(ch); i += 1
        prev_kind = 'op' if ch in '+-*/' else prev_kind
    return ''.join(out)

def _sin(x): return math.sin(math.radians(x))
def _cos(x): return math.cos(math.radians(x))
def _tan(x): return math.tan(math.radians(x))
SAFE = {'sqrt': math.sqrt, 'pi': math.pi, 'abs': abs, 'sin': _sin, 'cos': _cos, 'tan': _tan}

def ev(expr, env):
    code = prepare(expr)
    return eval(code, {**SAFE, **env}, {})

ARMAP = {
    'وزن/م': 'wbar', 'وزن السيخ': 'wbar', 'نسبة الطول': 'ratio',
    'فرق المنسوب': 'dh', 'المسافة الأفقية': 'dx', 'ميل': 'slope',
    'الطول المرسوم': 'Ldrawn', 'الطول الحقيقي': 'Lreal', 'المقياس': 'scale',
    'المساحة': 'A', 'القوة': 'P', 'العزم': 'M', 'الارتفاع': 'h', 'العرض': 'b',
    'العمق': 'd', 'القطر': 'D', 'الوزن': 'Ww', 'الكتلة': 'm', 'الردة': 'R',
    'عدد': 'n', 'الردود': 'r', 'الميل': 'slope', 'قوة': 'F', 'الارتفاع الكلي': 'h',
    'القوة بالكيلونيوتن': 'PkN', 'القوة بالنوتن': 'PN',
    'الطول بالمتر': 'Lm', 'الطول بالملم': 'Lmm',
    'المساحة بالمتر المربع': 'Am2', 'المساحة بالملم المربع': 'Amm2',
    'الكتلة بالكيلوجرام': 'm', 'الوزن بالنيوتن': 'Ww', 'الوزن بالكيلوجرام': 'm',
}

def parse_givens(qtext):
    g = {}
    seg = qtext
    for sep in ('بأن:', 'إذا كان:', 'أن:'):
        if sep in qtext:
            seg = qtext.split(sep, 1)[1]; break
    seg = re.sub(r'\(.*', '', seg)
    for m in re.finditer(r'([A-Za-z_\'\u0370-\u03ff\u2081\u2082\u2083][A-Za-z0-9_\'\u0370-\u03ff\u2081\u2082\u2083′,]*)\s*=\s*(-?\d[\d,]*(?:\.\d+)?)\s*([^\s،()=]*)', seg):
        name = phrase_map(m.group(1))
        if name in ('إذا', 'علمًا'): continue
        g[token_map(name)] = (num(m.group(2)), (m.group(3) or '').strip().rstrip(USTRIP))
    for m in re.finditer(r'([\u0600-\u06FF][\u0600-\u06FF ²³/]*?)\s*=\s*(-?\d[\d,]*(?:\.\d+)?)\s*([^\s،()=]*)', seg):
        name = m.group(1).strip()
        key = ARMAP.get(name) or PHMAP.get(name)
        if not key:
            mapped = phrase_map(name)
            if mapped != name and re.match(r'^[A-Za-z_][A-Za-z0-9_]*$', mapped): key = mapped
        if key:
            g[key] = (num(m.group(2)), (m.group(3) or '').strip().rstrip(USTRIP))
    return g

def parse_target(qtext):
    m = re.search(r'(?:احسب قيمة|ما قيمة)\s+(.+?)\s+(?:علمًا|إذا|،|\()', qtext)
    phrase = (m.group(1) if m else '')
    phrase = phrase_map(phrase.strip())
    if phrase in ARMAP: return ARMAP[phrase]
    if not phrase:
        m2 = re.search(r'(?:احسب قيمة|ما قيمة)\s+([^ ]+)', qtext)
        phrase = (m2.group(1) if m2 else '').strip().rstrip('؟?،.')
    if phrase in ARMAP: return ARMAP[phrase]
    phrase = phrase_map(phrase)
    toks = TOK.findall(phrase)
    if not toks: return None
    return token_map(max(toks, key=len))

def parse_declared_unit(q):
    if q.get('unit'): return q['unit'].strip()
    m = re.search(r'بوحدة ([^\s)]+)', q['q']) or re.search(r'الوحدة: ([^\s)]+)', q['q'])
    return m.group(1).strip().rstrip(USTRIP) if m else ''

def phrase_map(s0):
    s0 = s0.replace('y\u0304', '\u0233').replace('\u0304', '').replace('\u0332', '')
    s0 = s0.replace('\u0305', '').replace('\u0303', '')
    for a, b in PHRASES:
        s0 = s0.replace(a, b)
    return s0.strip()

def extract_formula(p):
    core = re.split(r'\s*[—–]\s*', p, maxsplit=1)[0]
    core = re.sub(r'^.*?[:：]\s*', '', core) if re.search(r'[:：]', core) else core
    if '=' not in core: return (None, None)
    lhs, rhs = core.split('=', 1)
    rhs = re.sub(r'\s*\([^)]*[\u0600-\u06FF][^)]*\)\s*$', '', rhs)
    lhs = re.sub(r'\s*\([^)]*[\u0600-\u06FF][^)]*\)\s*$', '', lhs)
    rhs = re.sub(r'\s*\([^+=\-*/×·²³⁴√][^+=\-*/×·²³⁴√]*\)\s*$', '', rhs).strip()
    if not lhs.strip() or not rhs.strip(): return (None, None)
    return (phrase_map(lhs.strip()), phrase_map(rhs.strip()))

def root_solve(lhs, rhs, tgt, env):
    def F(x):
        e = dict(env); e[tgt] = x
        try:
            v = ev(lhs, e) - ev(rhs, e)
            return None if isinstance(v, complex) else v
        except Exception: return None
    try:
        e = dict(env)
        probe = 12345.0
        lv = ev(lhs, {**e, tgt: probe}); rv = ev(rhs, {**e, tgt: probe})
        if isinstance(lv, complex) or isinstance(rv, complex): raise ValueError
        if abs(lv - probe) < 1e-6 and abs(rv - probe) > 1e-6:
            return ev(rhs, e)
        if abs(rv - probe) < 1e-6 and abs(lv - probe) > 1e-6:
            return ev(lhs, e)
    except Exception: pass
    prev_x, prev_f = None, None
    for i in range(-30, 200):
        x = 10 ** (i / 20)
        f = F(x)
        if f is None: prev_x, prev_f = x, None; continue
        if f == 0: return x
        if prev_f is not None and f * prev_f < 0:
            lo, hi = prev_x, x
            flo = prev_f
            for _ in range(200):
                mid = math.sqrt(lo * hi)
                fm = F(mid)
                if fm is None: break
                if fm == 0: return mid
                if fm * flo > 0: lo, flo = mid, fm
                else: hi = mid
            return math.sqrt(lo * hi)
        prev_x, prev_f = x, f
    return None

results = {'ok': 0, 'bad': [], 'skip': [], 'conv': []}

def accept(qid, computed_canon, dim, declared_unit, corr, tol, note):
    if computed_canon is None or (isinstance(computed_canon, float) and math.isnan(computed_canon)):
        results['skip'].append((qid, 'nan')); return
    f = FROM.get((dim, declared_unit))
    factors = [f] if f is not None else ([x for (d, u), x in FROM.items() if d == dim] if dim != '?' else [1e-6, 1e-3, 1e-2, 1, 1e2, 1e3, 1e6])
    if f is None and dim != '?':
        results['conv'].append((qid, dim, declared_unit))
    for fac in factors:
        v = computed_canon * fac
        if abs(v - corr) <= max(tol or 0, abs(corr) * 0.02, 1e-9):
            results['ok'] += 1
            return
    results['bad'].append((qid, corr, computed_canon, dim, declared_unit, note))

CONVQ = re.compile(r'(P_N|P_kN|L_mm|L_m|A_mm2|A_m2|A_mm²|A_m²|L_drawn|L_real)')

for lvl, qs in Q.items():
    for q in qs:
        if q['type'] not in ('numeric', 'mcq'): continue
        p = re.sub(r'\s+', ' ', q['explanation'].get('principle', ''))
        qt = q['q']
        g = parse_givens(qt)
        tgt = parse_target(qt)
        unit = parse_declared_unit(q)
        tol = (q.get('extra', {}) or {}).get('tol', 0) or 0 if q['type'] == 'numeric' else 0
        corr = q['correct'] if q['type'] == 'numeric' else num(q['options'][q['correct']])

        # unit-conversion formula family (raw values)
        if CONVQ.search(p):
            handled = False
            if 'P_N = P_kN × 1000' in p:
                if tgt == 'PN' and 'PkN' in g: accept(q['id'], g['PkN'][0] * 1000, 'F', 'N', corr, 0, 'Pconv'); handled = True
                elif tgt == 'PkN' and 'PN' in g: accept(q['id'], g['PN'][0], 'F', 'kN', corr, 0, 'Pconv'); handled = True
            elif 'L_mm = L_m × 1000' in p:
                if tgt == 'Lmm' and 'Lm' in g: accept(q['id'], g['Lm'][0] * 1000, 'L', 'mm', corr, 0, 'Lconv'); handled = True
                elif tgt == 'Lm' and 'Lmm' in g: accept(q['id'], g['Lmm'][0], 'L', 'm', corr, 0, 'Lconv'); handled = True
            elif 'A_mm² = A_m² × 10⁶' in p or 'A_mm2 = A_m2' in p:
                if tgt == 'Amm2' and 'Am2' in g: accept(q['id'], g['Am2'][0] * 1e6, 'A', 'mm²', corr, 0, 'Aconv'); handled = True
                elif tgt == 'Am2' and 'Amm2' in g: accept(q['id'], g['Amm2'][0], 'A', 'm²', corr, 0, 'Aconv'); handled = True
            if handled: continue

        lhs, rhs = extract_formula(p)
        if not lhs or not tgt:
            results['skip'].append((q['id'], 'no-formula/target')); continue
        fvars = {token_map(t) for t in TOK.findall(lhs + ' ' + rhs) if t not in ('sin', 'cos', 'tan')}
        if tgt not in fvars:
            lc = [token_map(t) for t in TOK.findall(lhs) if t not in ('sin', 'cos', 'tan')]
            if len(set(lc)) == 1: tgt = lc[0]
        env = {k: canon(v, u)[0] for k, (v, u) in g.items()}
        for cm in re.finditer(r'([A-Za-z_\'\u0370-\u03ff][A-Za-z0-9_\'\u0370-\u03ff′]*)\s*=\s*(-?[\d,]+(?:\.\d+)?)\s*(GPa|MPa|kPa|kN·m|kN|mm|m)?', re.sub(r'\(.*?\)', lambda mm: mm.group(0) if re.search(r'[A-Za-z_\'\u0370-\u03ff]\s*=', mm.group(0)) else ' ', p)):
            ck = token_map(cm.group(1))
            if ck not in env and ck != tgt:
                env[ck] = canon(num(cm.group(2)), (cm.group(3) or ''))[0]
        missing = [v for v in fvars if v != tgt and v not in env]
        spare = [k for k in env if k not in fvars]
        if len(missing) == 1 and len(spare) == 1:
            env[missing[0]] = env.pop(spare[0])
        sol = root_solve(lhs, rhs, tgt, env)
        if isinstance(sol, complex): sol = None
        if sol is None:
            results['skip'].append((q['id'], f'solve-fail {lhs}={rhs} tgt={tgt}')); continue
        dim = canon(*g[tgt])[1] if tgt in g else '?'
        accept(q['id'], sol, dim, unit, corr, tol, 'generic')

print(f"=== TIER2 v3: ok={results['ok']}  MISMATCH={len(results['bad'])}  skip={len(results['skip'])} ===")
groups = defaultdict(list)
for b in results['bad']:
    groups[b[5]].append(b)
for note, items in sorted(groups.items(), key=lambda x: -len(x[1])):
    print(f"--- [{note}] ×{len(items)} ---")
    for it in items[:15]:
        print(f"    ✗ {it[0]}: declared={it[1]} computed={it[2]:.4g} dim={it[3]} unit={it[4]}")
print(f"\nunit-dim notes: {len(results['conv'])}")
skip_reasons = defaultdict(list)
for sid, why in results['skip']:
    skip_reasons[why.split()[0] if why else '?'].append(sid)
print("skip reasons:", {k: len(v) for k, v in skip_reasons.items()})
for k, v in skip_reasons.items():
    if k != 'no-formula/target':
        for sid in v[:10]:
            print("   skip:", sid, dict(results['skip'])[sid][:90])
