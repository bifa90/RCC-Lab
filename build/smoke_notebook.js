/* smoke_notebook.js — اختبار المفكرة: FSRS · دفتر القوانين · المراجعة · الملاحظات */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const ROOT = path.resolve(__dirname, '..');
const html = fs.readFileSync(path.join(ROOT, 'index.html'), 'utf-8');

const errors = [];
const vc = new VirtualConsole();
vc.on('jsdomError', e => errors.push('jsdomError: ' + (e.stack || e.message)));
vc.on('error', (...a) => errors.push('console.error: ' + a.join(' ')));

const dom = new JSDOM(html, {
  url: 'file://' + ROOT + '/index.html',
  runScripts: 'dangerously', resources: 'usable', pretendToBeVisual: true, virtualConsole: vc,
  beforeParse(win) {
    try { delete win.fetch; } catch (e) { win.fetch = undefined; }
    win.matchMedia = q => ({ matches: false, media: q, addListener() {}, removeListener() {}, addEventListener() {}, removeEventListener() {} });
    win.AudioContext = function () {
      return { createOscillator: () => ({ connect() {}, start() {}, stop() {}, frequency: { value: 0, setValueAtTime() {}, exponentialRampToValueAtTime() {}, linearRampToValueAtTime() {} }, type: '' }),
               createGain: () => ({ connect() {}, gain: { value: 0, setValueAtTime() {}, exponentialRampToValueAtTime() {}, linearRampToValueAtTime() {} } }),
               get currentTime() { return 0; }, resume() {}, destination: {} };
    };
    win.scrollTo = () => {};
    win.Element.prototype.scrollIntoView = function () {};
  }
});

const win = dom.window;
const wait = ms => new Promise(r => setTimeout(r, ms));
const clickEl = el => { if (!el) return false; el.dispatchEvent(new win.MouseEvent('click', { bubbles: true, cancelable: true })); return true; };
const byAct = (act, v) => [...win.document.querySelectorAll('[data-act="' + act + '"]')].find(e => v === undefined || e.getAttribute('data-v') === v || e.getAttribute('data-id') === v);
const bodyText = () => { const c = win.document.body.cloneNode(true); c.querySelectorAll('script,style').forEach(n => n.remove()); return (c.textContent || '').replace(/\s+/g, ' '); };
let pass = 0, fail = 0;
function check(name, ok) { if (ok) { pass++; console.log('PASS | ' + name); } else { fail++; process.exitCode = 1; console.log('FAIL | ' + name); } }

(async () => {
  await wait(2200);
  clickEl(byAct('splash-done'));
  await wait(1000);

  // ── FSRS: رياضيات المجدوِل ──
  const F = win.RCLAB.FSRS;
  check('FSRS initS(3)=W2', Math.abs(F.initS(3) - 2.3065) < 1e-9);
  check('FSRS interval = S عند R=0.9', F.interval(10) === 10);
  const c0 = { id: 'T1', S: null, D: null, st: 0, step: 0, due: 0, last: null, lapses: 0, reps: 0, log: [] };
  const r1 = F.review(c0, 3, 1700000000000);
  check('FSRS أول مراجعة (عرفت) تعلّم→10 دقائق', r1.st === 0 && r1.step === 1 && Math.abs(r1.due - 1700000000000 - 6e5) < 1);
  const r2 = F.review(r1, 3, r1.due);
  check('FSRS ثانية (عرفت) تعلّم→مراجعة', r2.st === 1 && r2.step === null && r2.due > r2.last);
  const r3 = F.review(r2, 1, r2.due);
  check('FSRS نسيت تُنشئ إعادة تعلّم + lapses', r3.st === 2 && r3.lapses === 1);
  const r4 = F.review(r3, 3, r3.due);
  check('FSRS إتقان إعادة التعلّم يعود للمراجعة', r4.st === 1);

  // ── دفتر القوانين ──
  win.location.hash = '#/notebook';
  await wait(1800);
  check('المفكرة تُفتح', bodyText().includes('القوانين والمراجعة'));
  check('بطاقات مرسومة', win.document.querySelectorAll('.card').length > 10);
  const search = win.document.querySelector('#nbSearch');
  search.value = 'σ';
  search.dispatchEvent(new win.Event('input', { bubbles: true }));
  await wait(300);
  check('البحث يعمل (σ)', bodyText().includes('σ'));
  const kindBtn = byAct('nb-kind', 'symbol');
  clickEl(kindBtn); await wait(250);
  check('فلتر الرموز يعمل', bodyText().includes('بطاقة'));

  // ── مراجعة اليوم ──
  clickEl(byAct('nb-tab', 'review')); await wait(400);
  const t1 = bodyText();
  const drillUp = t1.includes('/ ') || t1.includes('أظهر الإجابة');
  check('الجرعة بدأت أو اكتملت', drillUp || t1.includes('لا بطاقات مستحقة'));
  for (let k = 0; k < 14 && byAct('card-reveal'); k++) {
    clickEl(byAct('card-reveal')); await wait(120);
    clickEl(byAct('card-rate', '3')); await wait(150);
  }
  const t2 = bodyText();
  check('اكتملت الجرعة أو تقدّمت', t2.includes('اكتملت الجرعة') || win.RCLAB.State.s.cards && Object.keys(win.RCLAB.State.s.cards).length > 0);
  const deckSize = Object.keys(win.RCLAB.State.s.cards || {}).length;
  check('بطاقات مجدولة في FSRS', deckSize > 0);
  console.log('   deck:', deckSize, '| newToday:', (win.RCLAB.State.s.cardNewDay || {}).count);

  // ── ملاحظاتي ──
  clickEl(byAct('nb-tab', 'notes')); await wait(400);
  const ta = win.document.querySelector('#noteTxt');
  check('حقل الملاحظة موجود', !!ta);
  ta.value = 'تذكّر: وحّد الوحدات قبل σ = P/A';
  clickEl(byAct('note-save')); await wait(300);
  check('الملاحظة حُفظت', bodyText().includes('تذكّر: وحّد الوحدات'));
  check('صفر أخطاء JS', errors.length === 0);
  if (errors.length) console.log(errors.slice(0, 4).join('\n'));
  console.log('== smoke_notebook: ' + pass + ' passed, ' + fail + ' failed ==');
})();
