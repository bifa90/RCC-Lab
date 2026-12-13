/* Smoke: الخطوة 6 — دمج المسارين (مسار واحد · وسم أساسي/متقدم · الهدف توصيات · إخفاء المتقدم) */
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

  console.log('== data tiers ==');
  const idx = R.Data.get ? await R.Data.get('worlds.json') : null;
  const flat = idx.levels || {};
  const tids = Object.keys(flat);
  const adv = tids.filter(id => flat[id].tier === 'advanced');
  const basic = tids.filter(id => flat[id].tier === 'basic');
  check('كل المستويات موسومة', tids.length >= 30 && adv.length + basic.length === tids.length, tids.length);
  check('المتقدم = 5 (W5) والباقي أساسي', adv.length === 5 && basic.length === tids.length - 5, adv.join(','));
  check('المتقدم = L5.x بالكامل', adv.every(id => id.indexOf('L5.') === 0), adv.join(','));

  console.log('== worlds visibility (مسار واحد) ==');
  R.State.s.profile.track = 'arch';
  const visArch = R.Worlds.visible();
  check('المعماري يرى 7 عوالم (سابقاً 6)', visArch.length === 7, visArch.length);
  check('منها W5', visArch.some(w => w.id === 'W5'));
  check('nextOf يعبر إلى W5', R.Worlds.nextOf('L4.4') === 'L5.1', R.Worlds.nextOf('L4.4'));
  check('nextOf يعبر من W5 إلى W6', R.Worlds.nextOf('L5.5') === 'L6.1', R.Worlds.nextOf('L5.5'));
  R.State.s.profile.track = 'civil';
  check('المدني يرى 7 عوالم', R.Worlds.visible().length === 7);

  console.log('== tree: وسم أساسي/متقدم ==');
  R.State.s.profile.track = 'arch';
  R.State.s.settings.hideAdvanced = false;
  await R.Router.go('tree');
  await wait(600);
  let t = bodyText();
  const advChips = win.document.querySelectorAll('.chip--adv').length;
  check('شجرة arch تعرض W5', t.indexOf('الخرسانة المسلحة 2') >= 0);
  check('وسم «متقدم» ظاهر', t.indexOf('متقدم') >= 0 && advChips >= 5, advChips);
  check('وسم «أساسي» ظاهر', t.indexOf('أساسي') >= 0);
  check('عنوان مسار واحد', t.indexOf('مسار واحد') >= 0);
  check('توصية الهدف المعروضة', t.indexOf('توصية') >= 0);
  check('عالم متقدم موسوم', t.indexOf('عالم متقدم') >= 0);

  console.log('== إخفاء المتقدم ==');
  R.State.s.settings.hideAdvanced = true;
  R.State.level('L4.4').state = 'passed';   // حتى يُختبر أن المتقدم المخفي لا يسدّ الطريق
  await R.Router.go('tree');
  await wait(600);
  t = bodyText();
  check('W5 مخفية عن القائمة', t.indexOf('الخرسانة المسلحة 2') < 0);
  check('تبقى العوالم الأخرى', t.indexOf('الخرسانة المسلحة 1') >= 0);
  check('nextOf يتخطى المتقدم', R.Worlds.nextOf('L4.4') === 'L6.1', R.Worlds.nextOf('L4.4'));
  check('المستوى المخفي لا يسدّ التالي', R.Prog.isOpen('L6.1') === true, R.Prog.isOpen('L6.1'));

  console.log('== التقدم لا يتأثر ==');
  R.State.level('L5.1').state = 'passed';
  const p5 = R.Prog.worldProgress('W5');
  check('تقدم W5 يُحتسب (1/5) والمستوى مخفي', p5.done === 1 && p5.total === 5, JSON.stringify(p5));
  check('الإنجاز يشمل كل المستويات', R.Worlds.order.length === tids.length, R.Worlds.order.length);

  console.log('== الهدف توصيات فقط ==');
  R.State.s.settings.hideAdvanced = false;
  R.State.s.profile.track = null;   // لم يُحدد الهدف بعد
  await R.Router.go('start');
  await wait(600);
  t = bodyText();
  check('شاشة البداية: التوصيات فقط', t.indexOf('يؤثر على التوصيات فقط') >= 0);
  check('زر بدء بلا هدف', !!win.document.querySelector('[data-act="skip-goal"]'));
  check('بطاقتا هدف (مدني/معماري)', t.indexOf('الهدف: مدني') >= 0 && t.indexOf('الهدف: معماري') >= 0);

  // «ابدأ مباشرة» → شجرة بلا تحديد هدف
  const skipBtn = win.document.querySelector('[data-act="skip-goal"]');
  if (skipBtn) { skipBtn.dispatchEvent(new win.MouseEvent('click', { bubbles: true, cancelable: true })); await wait(600); }
  check('تخطي الهدف يذهب للشجرة', bodyText().indexOf('مسار واحد للجميع') >= 0);
  check('onboarded بعد التخطي', R.State.s.profile.onboarded === true);

  await R.Router.go('settings');
  await wait(600);
  t = bodyText();
  check('إعداد إخفاء المتقدم', t.indexOf('إخفاء المستويات المتقدمة') >= 0);
  check('شارة الهدف في الإعدادات', t.indexOf('هدفك (للمساعدة والتوصيات)') >= 0);
  check('لا نص «يُخفي World 5»', t.indexOf('يُخفي World 5') < 0);

  console.log('== console errors ==');
  check('0 أخطاء', errors.length === 0, errors.join(' | '));

  console.log('== smoke_merge: ' + passed + ' passed, ' + failed + ' failed ==');
  win.close();
  process.exit(failed ? 1 : 0);
})().catch(e => { console.error('FATAL', e); process.exit(1); });
