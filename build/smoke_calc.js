/* smoke_calc.js — اختبار الحاسبة العلمية: CalcEval + الواجهة + التحويلات */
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
const byAct = (act, v) => [...win.document.querySelectorAll('[data-act="' + act + '"]')].find(e => v === undefined || e.getAttribute('data-v') === v);
let pass = 0, fail = 0;
function check(name, ok) {
  if (ok) { pass++; console.log('PASS | ' + name); }
  else { fail++; process.exitCode = 1; console.log('FAIL | ' + name); }
}

(async () => {
  await wait(2200);
  clickEl(byAct('splash-done'));
  await wait(1000);

  // ── اختبارات CalcEval مباشرة ──
  const E = win.CalcEval;
  check('CalcEval 2+3=5', E('2+3') === 5);
  check('CalcEval 2×3=6', E('2×3') === 6);
  check('CalcEval (2+3)×4=20', E('(2+3)×4') === 20);
  check('CalcEval √(9)=3', E('√(9)') === 3);
  check('CalcEval 2^10=1024', E('2^10') === 1024);
  check('CalcEval 50%=0.5', E('50%') === 0.5);
  check('CalcEval 1÷4=0.25', E('1÷4') === 0.25);
  check('CalcEval sin(30)=0.5', Math.abs(E('sin(30)') - 0.5) < 1e-9);
  check('CalcEval 0.5−0.25=0.25', E('0.5−0.25') === 0.25);
  check('CalcEval قوس مفتوح يُغلق تلقائيًا: √(16 = 4', E('√(16') === 4);
  check('CalcEval رفض تعبير فاسد', E('2++') === null);
  check('CalcEval رفض القسمة على صفر', E('1÷0') === null);

  // ── الواجهة ──
  const btn = byAct('calc');
  check('زر الحاسبة في الشريط العلوي', !!btn);
  clickEl(btn);
  await wait(500);
  check('اللوح مفتوح', win.document.querySelector('#calcSheet').getAttribute('data-open') === '1');
  check('لوحة المفاتيح مرسومة', win.document.querySelectorAll('[data-act="calc-key"]').length === 29);
  for (const k of ['1', '2', '+', '3', '=']) clickEl(byAct('calc-key', k));
  await wait(200);
  check('12+3=15 عبر اللوحة', win.document.querySelector('#calcRes').textContent === '15');

  clickEl(byAct('calc-key', 'AC'));
  for (const k of ['√', '9', '=']) clickEl(byAct('calc-key', k));
  await wait(200);
  check('√(9)=3 عبر اللوحة', win.document.querySelector('#calcRes').textContent === '3');

  clickEl(byAct('calc-key', 'AC'));
  clickEl(byAct('calc-key', '1'));
  clickEl(byAct('calc-conv', '0')); // kN → N
  await wait(200);
  check('تحويل kN→N: 1 → 1000', win.document.querySelector('#calcRes').textContent === '1000');

  clickEl(byAct('calc-close'));
  await wait(200);
  check('الإغلاق يعمل', win.document.querySelector('#calcSheet').getAttribute('data-open') === '0');

  check('صفر أخطاء JS', errors.length === 0);
  if (errors.length) console.log(errors.join('\n'));
  console.log('== smoke_calc: ' + pass + ' passed, ' + fail + ' failed ==');
})();
