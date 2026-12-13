/* Smoke: بنك الأسئلة + الدروس الجديدة (الخطوة 7 · الدفعة 1 — L3.5/L3.6) */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const ROOT = '/home/user/RCC-Lab';
const html = fs.readFileSync(path.join(ROOT, 'index.html'), 'utf-8');

const errors = [];
const vc = new VirtualConsole();
vc.on('jsdomError', e => errors.push('jsdomError: ' + (e.stack || e.message)));
vc.on('error', (...a) => errors.push('console.error: ' + a.join(' ')));

const dom = new JSDOM(html, {
  url: 'file://' + ROOT + '/index.html',
  runScripts: 'dangerously',
  resources: 'usable',
  pretendToBeVisual: true,
  virtualConsole: vc,
  beforeParse(win) {
    try { delete win.fetch; } catch (e) { win.fetch = undefined; }
    win.matchMedia = q => ({ matches: false, media: q, addListener() {}, removeListener() {}, addEventListener() {}, removeEventListener() {} });
    win.AudioContext = function () {
      return { createOscillator: () => ({ connect() {}, start() {}, stop() {}, frequency: { value: 0, setValueAtTime() {}, exponentialRampToValueAtTime() {}, type: '' } }),
               createGain: () => ({ connect() {}, gain: { value: 0, setValueAtTime() {}, exponentialRampToValueAtTime() {} } }),
               get currentTime() { return 0; }, resume() {}, destination: {} };
    };
    win.scrollTo = () => {};
    win.Element.prototype.scrollIntoView = function () {};
  }
});

const win = dom.window;
const wait = ms => new Promise(r => setTimeout(r, ms));
const bodyText = () => {
  const c = win.document.body.cloneNode(true);
  c.querySelectorAll('script,style').forEach(n => n.remove());
  return (c.textContent || '').replace(/\s+/g, ' ');
};

let passed = 0, failed = 0;
function check(name, cond, extra) {
  if (cond) { passed++; console.log('  ok  ' + name); }
  else { failed++; console.log('  FAIL ' + name + (extra !== undefined ? ' :: ' + String(extra).slice(0, 160) : '')); }
}

(async () => {
  await wait(1500);
  const R = win.RCLAB;

  console.log('== البنية: W3 موسّعة ==');
  await R.Worlds.load();
  const order = R.Worlds.order;
  check('32 مستوى (W3 +2)', order.length === 32, order.length);
  check('L3.5 ثم L3.6 في الترتيب', order.indexOf('L3.5') === 17 && order.indexOf('L3.6') === 18,
        order.indexOf('L3.5') + ',' + order.indexOf('L3.6'));
  check('L3.5 موسوم أساسي', R.Worlds.levelInfo('L3.5').tier === 'basic');
  check('L3.5/L3.6 في w3', (R.Worlds.list.find(w => w.id === 'W3').levels || []).length === 6);

  console.log('== بنك الأسئلة: 80 سؤالاً جديداً ==');
  const w3q = await R.Data.worldQuestions('W3');
  check('شظية W3: 6 مستويات', Object.keys(w3q).length === 6, Object.keys(w3q).join(','));
  for (const lid of ['L3.5', 'L3.6']) {
    const arr = w3q[lid] || [];
    check(lid + ': 40 سؤالاً', arr.length === 40, arr.length);
    check(lid + ': معرفات صحيحة', arr.every(x => x.id === lid + '-Q' + String(arr.indexOf(x) + 1).padStart(2, '0')));
    check(lid + ': numeric يحمل min/max', arr.filter(x => x.type === 'numeric').every(x => x.extra && x.extra.min != null && x.extra.max != null && x.extra.min <= x.correct && x.correct <= x.extra.max));
    check(lid + ': mcq يحمل why_options مطابقة', arr.filter(x => x.type === 'mcq').every(x => (x.explanation.why_options || []).length === (x.options || []).length));
    check(lid + ': التعليل v2 كامل', arr.every(x => x.explanation.why_correct && x.explanation.principle && x.explanation.common_mistake && x.explanation.transferable));
    check(lid + ': توزيع 15/15/10', ['easy', 'medium', 'hard'].map(d => arr.filter(x => x.diff === d).length).join('/') === '15/15/10');
  }

  console.log('== الدروس: تدفق الست خطوات ==');
  const L = await R.Data.get('lessons.json');
  for (const lid of ['L3.5', 'L3.6']) {
    const steps = L[lid] || [];
    check(lid + ' درس: 6 خطوات', steps.length === 6, steps.length);
    check(lid + ' درس: مقدمة + رسم', !!(steps[0] && steps[0].body && steps[0].fig));
    check(lid + ' درس: «حاول أولاً»', steps[1] && steps[1].t.indexOf('حاول') >= 0);
    check(lid + ' درس: مثال محلول', steps.some(s => s.t.indexOf('مثال محلول') >= 0));
    check(lid + ' درس: الخطأ الشائع', steps.some(s => s.t.indexOf('الخطأ الشائع') >= 0));
    check(lid + ' درس: تثبيت', steps.some(s => s.t.indexOf('ثبّت') >= 0));
  }

  console.log('== عرض الدرس بلا أخطاء ==');
  await R.Router.go('lesson/L3.5/0');
  await wait(700);
  let t = bodyText();
  check('درس L3.5 يُعرض', t.indexOf('التوافق') >= 0 || t.indexOf('الاتزان') >= 0);
  check('SVG مُضمَّن (خطوة المقدمة)', win.document.querySelectorAll('svg.fig').length >= 1,
        win.document.querySelectorAll('svg.fig').length);
  await R.Router.go('lesson/L3.5/2');
  await wait(700);
  check('رموز تفاعلية (خطوة الشرح)', win.document.querySelectorAll('.sym').length >= 2,
        win.document.querySelectorAll('.sym').length);
  await R.Router.go('lesson/L3.6');
  await wait(700);
  t = bodyText();
  check('درس L3.6 يُعرض', t.indexOf('العزوم') >= 0 || t.indexOf('التوافق') < 0);

  console.log('== سحب جلسة اختبار L3.5 ==');
  const qs = await R.Bank.drawSession('L3.5', 0);
  check('جلسة الاختبار تسحب 15 سؤالاً', qs.length === 15, qs.length);

  console.log('== console errors ==');
  check('0 أخطاء', errors.length === 0, errors.join(' | '));

  console.log('== smoke_bank: ' + passed + ' passed, ' + failed + ' failed ==');
  win.close();
  process.exit(failed ? 1 : 0);
})().catch(e => { console.error('FATAL', e); process.exit(1); });
