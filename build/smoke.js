/* Smoke test 3: full journey on file:// — lesson -> quiz -> answer -> result paths */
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
      return { createOscillator: () => ({ connect() {}, start() {}, stop() {}, frequency: { value: 0, setValueAtTime() {}, exponentialRampToValueAtTime() {} }, type: '' }),
               createGain: () => ({ connect() {}, gain: { value: 0, setValueAtTime() {}, exponentialRampToValueAtTime() {}, linearRampToValueAtTime() {} } }),
               get currentTime() { return 0; }, resume() {}, destination: {} };
    };
    win.scrollTo = () => {};
    win.Element.prototype.scrollIntoView = function () {};
  }
});

const win = dom.window;
const wait = ms => new Promise(r => setTimeout(r, ms));
const text = () => {
  const clone = win.document.body.cloneNode(true);
  clone.querySelectorAll('script,style').forEach(n => n.remove());
  return (clone.textContent || '').replace(/\s+/g, ' ').slice(0, 300);
};
const clickEl = el => { if (!el) return false; el.dispatchEvent(new win.MouseEvent('click', { bubbles: true, cancelable: true })); return true; };
const byAct = (act, id) => [...win.document.querySelectorAll('[data-act="' + act + '"]')].find(e => !id || e.getAttribute('data-id') === id || e.getAttribute('data-to') === id || e.getAttribute('data-v') === id);

(async () => {
  await wait(2500);
  console.log('== boot:', text().slice(0, 120));
  clickEl(byAct('splash-done')); await wait(1500);
  clickEl(byAct('set-track', 'civil')); await wait(800);
  console.log('== track set, now:', text().slice(0, 120));

  // navigate directly to lesson L0.1 via hash
  win.location.hash = '#/lesson/L0.1';
  await wait(2500);
  console.log('== lesson L0.1:', text());
  const steps = [...win.document.querySelectorAll('[data-act="lesson-next"],[data-act="lesson-prev"]')];
  console.log('   lesson nav buttons:', steps.map(b => b.getAttribute('data-act')).join(','));

  // walk through all lesson steps
  for (let i = 0; i < 12; i++) {
    const next = byAct('lesson-next');
    if (!next || next.disabled) break;
    clickEl(next); await wait(150);
  }
  console.log('== after stepping:', text().slice(0, 250));
  const quizBtn = byAct('start-quiz');
  console.log('   start-quiz visible:', !!quizBtn);

  if (quizBtn) {
    clickEl(quizBtn);
    await wait(3000);
    console.log('== QUIZ:', text());
    // mirror loaded question shards?
    console.log('   mirrors loaded:', Object.keys(win.__RC_FB__ || {}).join(', '));

    // answer a question: pick first option of each type generically
    const opt = win.document.querySelector('[data-act="opt"]');
    if (opt) { console.log('   clicking option:', (opt.textContent || '').slice(0, 40)); clickEl(opt); await wait(600); }
    const check = byAct('check');
    console.log('   check button present after select:', !!check);
    if (check) { clickEl(check); await wait(1500); console.log('== after check:', text().slice(0, 320)); }
    const nextQ = byAct('next-q');
    console.log('   next-q present:', !!nextQ);
    if (nextQ) { clickEl(nextQ); await wait(1000); console.log('== next-q:', text().slice(0, 200)); }
    // test skip
    const skip = byAct('skip-q');
    if (skip) { clickEl(skip); await wait(1200); console.log('== after skip:', text().slice(0, 250)); }
  }

  console.log('=== ERRORS:', errors.length, '===');
  errors.slice(0, 10).forEach(e => console.log('  ✗', e.slice(0, 400)));
  process.exit(errors.length ? 1 : 0);
})();
