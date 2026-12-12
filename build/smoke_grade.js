/* smoke_grade.js — اختبار حدود الإجابة min/max: قبول ما بين الحدين فقط */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const ROOT = path.resolve(__dirname, '..');
const html = fs.readFileSync(path.join(ROOT, 'index.html'), 'utf-8');

function boot() {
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
  return { dom, win: dom.window, errors };
}

const wait = ms => new Promise(r => setTimeout(r, ms));
const clickEl = (win, el) => { if (!el) return false; el.dispatchEvent(new win.MouseEvent('click', { bubbles: true, cancelable: true })); return true; };
const byAct = (win, act, v) => [...win.document.querySelectorAll('[data-act="' + act + '"]')].find(e => !v || e.getAttribute('data-id') === v || e.getAttribute('data-to') === v || e.getAttribute('data-v') === v);

async function toNumericQuiz(win) {
  await wait(2200);
  clickEl(win, byAct(win, 'splash-done')); await wait(1200);
  clickEl(win, byAct(win, 'set-track', 'civil')); await wait(700);
  win.location.hash = '#/lesson/L0.1'; await wait(2200);
  for (let i = 0; i < 12; i++) {
    const next = byAct(win, 'lesson-next');
    if (!next || next.disabled) break;
    clickEl(win, next); await wait(120);
  }
  const quizBtn = byAct(win, 'start-quiz');
  if (!quizBtn) throw new Error('start-quiz not found');
  clickEl(win, quizBtn); await wait(2600);
  // اتجاوز الأسئلة حتى أول سؤال رقمي (skip يعرض التغذية الراجعة ثم next-q يتقدم)
  for (let k = 0; k < 16; k++) {
    const cur = win.RCLAB && win.RCLAB.Session && win.RCLAB.Session.cur;
    if (!cur) throw new Error('no session');
    const q = cur.qs[cur.i];
    if (q && q.type === 'numeric') return q;
    const skip = byAct(win, 'skip-q');
    if (!skip) throw new Error('no skip button at k=' + k);
    clickEl(win, skip); await wait(700);
    const nq = byAct(win, 'next-q');
    if (nq) { clickEl(win, nq); await wait(600); }
  }
  throw new Error('no numeric question found');
}

async function scenario(name, pick) {
  const { win, errors } = boot();
  try {
    const q = await toNumericQuiz(win);
    const v = pick(q);
    const inp = win.document.querySelector('#numIn');
    if (!inp) throw new Error('no #numIn');
    inp.value = String(v);
    clickEl(win, byAct(win, 'check'));
    await wait(1200);
    const clone = win.document.body.cloneNode(true);
    clone.querySelectorAll('script,style').forEach(n => n.remove());
    const body = (clone.textContent || '').replace(/\s+/g, ' ');
    const ok = body.indexOf('✔ إجابة صحيحة') >= 0;
    const bad = body.indexOf('✘ إجابة خاطئة') >= 0;
    const rangeShown = body.indexOf('الإجابة المقبولة: بين') >= 0;
    const expect = pick.expect;
    const pass = (expect === 'ok' && ok && !bad) || (expect === 'bad' && bad && !ok);
    console.log((pass ? 'PASS' : 'FAIL') + ' | ' + name + ' | input=' + v + ' | correct=' + q.correct + ' | bounds=[' + q.extra.min + ', ' + q.extra.max + '] | verdict=' + (ok ? 'ok' : (bad ? 'bad' : 'none')) + ' | range-line=' + rangeShown + ' | js-errors=' + errors.length);
    if (!pass || errors.length) process.exitCode = 1;
  } catch (e) {
    console.log('FAIL | ' + name + ' | ' + e.message);
    process.exitCode = 1;
  }
}

(async () => {
  await scenario('الإجابة الصحيحة تُقبل', Object.assign(q => q.correct, { expect: 'ok' }));
  await scenario('منتصف النطاق يُقبل', Object.assign(q => (q.extra.min + q.extra.max) / 2, { expect: 'ok' }));
  await scenario('أقل من الحد الأدنى يُرفض', Object.assign(q => q.extra.min - Math.abs(q.correct) * 0.05 - 0.01, { expect: 'bad' }));
  await scenario('أعلى من الحد الأقصى يُرفض', Object.assign(q => q.extra.max + Math.abs(q.correct) * 0.05 + 0.01, { expect: 'bad' }));
  console.log('== smoke_grade done, exit=' + (process.exitCode || 0));
})();
