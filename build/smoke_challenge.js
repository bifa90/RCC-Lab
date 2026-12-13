/* smoke_challenge.js — اختبار تحدي «؟»: سحب · إجابة · مكافآت · شاشة النتيجة */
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

  const chBtn = byAct('challenge');
  check('زر «؟» في الشريط العلوي', !!chBtn);
  clickEl(chBtn);
  await wait(2500);

  const chip = bodyText();
  check('شاشة التحدي مفتوحة (شارة التحدي)', chip.includes('تحدٍّ «؟»'));
  check('بلا زر تخطّي في التحدي', !byAct('skip-q'));

  // احصر الجولة في الأسئلة القابلة للتشغيل الآلي
  const s = win.RCLAB.Session.cur;
  check('الجولة 4 أسئلة', s && s.qs.length === 4);
  s.qs = s.qs.filter(q => ['mcq', 'tf', 'numeric'].includes(q.type));
  check('بعد التقييد بقيت أسئلة للتشغيل', s.qs.length >= 1);

  for (let k = 0; k < 12; k++) {
    const cur = win.RCLAB.Session.cur;
    if (!cur) break;
    const q = cur.qs[cur.i];
    if (!q) break;
    if (q.type === 'numeric') {
      const inp = win.document.querySelector('#numIn');
      inp.value = String(q.correct);
    } else {
      const opt = win.document.querySelector('[data-act="opt"][data-i="' + q.correct + '"]');
      clickEl(opt); await wait(150);
    }
    clickEl(byAct('check'));
    await wait(600);
    clickEl(byAct('next-q'));
    await wait(500);
  }

  await wait(600);
  const t = bodyText();
  check('شاشة النتيجة: عنوان التحدي', t.includes('نتيجة التحدي «؟»'));
  check('شاشة النتيجة: زر تحدٍّ جديد', !!byAct('challenge'));
  const st = win.RCLAB.State.s.stats;
  check('الإحصاءات سُجّلت (challenges)', (st.challenges || 0) >= 1);
  console.log('   stats:', JSON.stringify({ challenges: st.challenges, wins: st.challengeWins, perfect: st.challengePerfect, weakBoost: st.weakBoost }), '| xp:', win.RCLAB.State.s.xp);
  check('فوز مسجّل (75%+)', (st.challengeWins || 0) >= 1);
  check('شارة «أول تحدٍّ» مُنحت', !!win.RCLAB.State.s.badges.B91);
  check('صفر أخطاء JS', errors.length === 0);
  if (errors.length) console.log(errors.join('\n'));
  console.log('== smoke_challenge: ' + pass + ' passed, ' + fail + ' failed ==');
})();
