/*
 * Shared front-end core: state, job matching, templates and page chrome.
 * Classic script (no modules) so pages also open straight from disk.
 * Back-end hook points are marked "API:" — see web/README.md.
 */
(function () {
  'use strict';
  const IA = (window.IA = {});
  const DEMO = window.IA_DEMO;
  const INVENTORY = window.IA_JOBS || { updatedAt: null, jobs: [] };
  const KEY = 'ia.state.v1';
  IA.LOGO_PATH = '../assets/logos/';

  /* ---------- Helpers ---------- */
  IA.esc = (v) => String(v == null ? '' : v).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  IA.$ = (sel, root) => (root || document).querySelector(sel);
  IA.$$ = (sel, root) => Array.from((root || document).querySelectorAll(sel));
  IA.clone = (o) => JSON.parse(JSON.stringify(o));
  IA.initials = (name) => String(name || '?').split(/\s+/).map((p) => p[0]).slice(0, 2).join('').toUpperCase();
  IA.first = (name) => String(name || '').split(/\s+/)[0];
  IA.icon = {
    mark: '<svg width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="#fff" stroke-width="1.8" aria-hidden="true"><path d="M2 4h12M2 8h8M2 12h5"/></svg>',
    check: '<svg width="14" height="14" viewBox="0 0 14 14" fill="none" stroke="currentColor" stroke-width="2.2" aria-hidden="true"><path d="M2.5 7.5l3 3 6-7"/></svg>'
  };

  /* ---------- Dates ---------- */
  IA.monday = (d) => { const x = new Date(d || Date.now()); x.setHours(0, 0, 0, 0); const day = (x.getDay() + 6) % 7; x.setDate(x.getDate() - day); return x; };
  IA.fmt = (d, opts) => new Intl.DateTimeFormat('en-US', opts || { month: 'short', day: 'numeric' }).format(new Date(d));
  IA.weekLabel = () => 'Week of ' + IA.fmt(IA.monday());
  IA.inventoryDate = () => (INVENTORY.updatedAt ? IA.fmt(INVENTORY.updatedAt, { month: 'short', day: 'numeric', year: 'numeric' }) : 'unknown date');

  /* ---------- State (localStorage, safe) ---------- */
  function defaults() {
    return {
      version: 1,
      isDemo: true,
      onboarded: true,
      user: IA.clone(DEMO.user),
      resume: { fileName: DEMO.resume.fileName, demo: true },
      prefs: IA.clone(DEMO.prefs),
      tasksDone: { mon: true, tue: true },
      saved: null, // filled lazily from demo applications
      people: {},
      messages: {},
      notes: {},
      polisher: { accepted: [], skipped: [] },
      notifications: { weekly: true, matches: true, deadlines: true, followups: false }
    };
  }
  let memory = null;
  IA.state = function () {
    if (memory) return memory;
    try { const raw = localStorage.getItem(KEY); memory = raw ? Object.assign(defaults(), JSON.parse(raw)) : defaults(); }
    catch (e) { memory = defaults(); }
    if (!memory.saved) memory.saved = demoSaved();
    return memory;
  };
  IA.save = function (mutator) {
    const s = IA.state();
    if (mutator) mutator(s);
    try { localStorage.setItem(KEY, JSON.stringify(s)); } catch (e) { /* storage unavailable: keep in memory */ }
    return s;
  };
  IA.reset = function (blank) {
    try { localStorage.removeItem(KEY); } catch (e) {}
    memory = null;
    if (blank) IA.save((s) => { Object.assign(s, blank); });
  };

  /* ---------- Jobs and matching ---------- */
  const ROLE_RULES = {
    'Strategy and BizOps': { fam: ['Corporate strategy', 'Consulting', 'Other MBA roles'], re: /strateg|bizops|business operations|corporate development/i },
    'Investing and VC': { fam: ['Investment management', 'Investment banking'], re: /venture|private equity|investment (analyst|associate|management|banking|team)|investor relations|asset management|\bvc\b/i },
    'Product management': { fam: ['Product management', 'Product marketing'], re: /product/i },
    'Finance and corp dev': { fam: ['Finance', 'Investment banking'], re: /financ|treasury|fp&a|corporate development|accounting/i },
    'Operations': { fam: ['Operations', 'Supply chain', 'Revenue operations'], re: /operation|supply chain|logistic|procure|purchas/i },
    'Marketing': { fam: ['Marketing', 'Product marketing', 'Sales and partnerships'], re: /marketing|brand|growth|partnership/i },
    'Data and analytics': { fam: ['Analytics'], re: /\bdata\b|analytic/i }
  };
  const INDUSTRY_RULES = {
    'Fintech': /robinhood|stripe|affirm|fintech|payment|capital one|intuit|plaid|chime|vanguard|bank/i,
    'Venture capital': /venture/i,
    'Energy and cleantech': /energy|solar|climate|sustainab|power|utility|edison|clean/i,
    'Consumer tech': /pinterest|airbnb|lyft|doordash|figma|google|amazon|gofundme|fanatics|adobe|netflix|uber/i,
    'Consulting': /consult|bain|accenture|alixpartners|pwc|advisory/i,
    'Investment banking': /investment bank|piper sandler|goldman|capital markets/i,
    'Healthcare': /health|pharma|medical|biotech|amgen|medtronic|humana|mckesson|johnson/i,
    'Industrial and manufacturing': /manufactur|industrial|general motors|whirlpool|formlabs|anduril|zoox|cargill|fedex|ups/i
  };
  const LOCATION_RULES = {
    'New York': /new york|\bny\b|nyc|brooklyn/i,
    'DC area': /washington|\bdc\b|arlington|virginia|maryland|mclean/i,
    'SF Bay Area': /san francisco|palo alto|menlo park|san jose|bay area|mountain view|oakland|sunnyvale|south san francisco/i,
    'Boston': /boston|cambridge|somerville/i,
    'Chicago': /chicago/i,
    'Remote': /remote/i
  };
  IA.OPTIONS = {
    industries: Object.keys(INDUSTRY_RULES),
    roles: Object.keys(ROLE_RULES),
    locations: Object.keys(LOCATION_RULES)
  };

  IA.score = function (job, prefs) {
    const text = job.title + ' ' + job.company;
    const reasons = [];
    let score = 0;
    const role = prefs.roles.find((r) => ROLE_RULES[r] && (ROLE_RULES[r].re.test(job.title) || job.families.some((f) => ROLE_RULES[r].fam.includes(f))));
    if (role) { score += 3; reasons.push({ ok: true, text: 'Matches your target role: ' + role }); }
    else reasons.push({ ok: false, text: 'Outside your target roles' });
    const industry = prefs.industries.find((i) => INDUSTRY_RULES[i] && INDUSTRY_RULES[i].test(text));
    if (industry) { score += 2; reasons.push({ ok: true, text: 'In one of your industries: ' + industry }); }
    const known = job.location && job.location !== 'Not stated';
    const place = known && prefs.locations.find((l) => LOCATION_RULES[l] && LOCATION_RULES[l].test(job.location));
    if (place) { score += 1; reasons.push({ ok: true, text: 'In one of your locations: ' + place }); }
    else if (known) reasons.push({ ok: false, text: 'Outside your locations (' + job.location + ')' });
    else reasons.push({ ok: false, text: 'Location not stated in the posting' });
    if (/\bmba\b|master/i.test(job.title) || job.mbaEvidence) { score += 1; reasons.push({ ok: true, text: 'The posting names MBA or master’s students' }); }
    const fit = score >= 5 ? 'Strong fit' : score >= 3 ? 'Good fit' : score >= 1 ? 'Possible fit' : 'Stretch';
    return { score, fit, reasons };
  };
  IA.fitClass = (fit) => ({ 'Strong fit': 'badge--strong-fit', 'Good fit': 'badge--good-fit', 'Possible fit': 'badge--good-fit', 'Stretch': 'badge--stretch' }[fit]);

  let ranked = null, rankedKey = '';
  IA.rankedJobs = function () {
    const prefs = IA.state().prefs;
    const key = JSON.stringify(prefs);
    if (ranked && key === rankedKey) return ranked;
    ranked = INVENTORY.jobs.map((j) => Object.assign({}, j, IA.score(j, prefs)))
      .sort((a, b) => b.score - a.score || (a.company === 'Not stated') - (b.company === 'Not stated') || a.id.localeCompare(b.id));
    rankedKey = key;
    return ranked;
  };
  IA.weeklyJobs = () => IA.rankedJobs().slice(0, IA.state().prefs.jobs);
  IA.job = (id) => IA.rankedJobs().find((j) => j.id === id);
  IA.inventoryCount = () => INVENTORY.jobs.length;

  function demoSaved() {
    const out = {};
    DEMO.applications.forEach((a) => {
      const j = INVENTORY.jobs.find((x) => x.title.indexOf(a.match) === 0);
      if (j) out[j.id] = { status: a.status, resume: a.resume, applied: a.applied || '', next: a.next };
    });
    return out;
  }

  /* ---------- Logo tile (one standard everywhere) ---------- */
  IA.logoTile = function (job, size) {
    const company = job.company || 'Not stated';
    const label = company === 'Not stated' ? 'Employer not stated' : company;
    const cls = 'logo-tile logo-tile--' + (size || 44);
    if (job.logo) {
      return '<span class="' + cls + '"><img src="' + IA.esc(IA.LOGO_PATH + job.logo) + '" alt="' + IA.esc(label) + '" onerror="this.parentNode.textContent=\'' + IA.esc(company[0] || '?').replace(/'/g, '') + '\'"></span>';
    }
    return '<span class="' + cls + '" role="img" aria-label="' + IA.esc(label) + '">' + IA.esc(company === 'Not stated' ? '?' : company[0].toUpperCase()) + '</span>';
  };
  IA.companyLabel = (job) => (job.company === 'Not stated' ? 'Employer: check posting' : job.company);

  /* ---------- People and messages ---------- */
  const STAGES = ['suggested', 'sent', 'replied', 'booked', 'met'];
  IA.STAGE_NAMES = { suggested: 'Suggested', sent: 'Note sent', replied: 'Replied', booked: 'Chat booked', met: 'Met' };
  IA.people = function () {
    const s = IA.state();
    return DEMO.people.map((p) => Object.assign({}, p, { stage: (s.people[p.id] && s.people[p.id].stage) || p.stage }));
  };
  IA.advance = function (id) {
    const p = IA.people().find((x) => x.id === id);
    const next = STAGES[Math.min(STAGES.indexOf(p.stage) + 1, STAGES.length - 1)];
    IA.save((s) => { s.people[id] = Object.assign({}, s.people[id], { stage: next }); });
    return next;
  };
  IA.message = function (p) {
    const s = IA.state();
    if (s.messages[p.id + ':' + p.stage]) return s.messages[p.id + ':' + p.stage];
    const me = IA.first(s.user.name) || 'Alex';
    const school = s.user.school || 'my school';
    const focus = s.prefs.roles[0] || 'MBA';
    const goal = s.user.goal === 'fulltime' ? 'full-time roles' : 'internships';
    const f = IA.first(p.name);
    switch (p.stage) {
      case 'suggested': return 'Hi ' + f + ", I'm an " + (s.user.program || 'MBA') + ' student at ' + school + ' recruiting for ' + focus + ' ' + goal + '. Your work at ' + p.company + ' stood out to me. Would you be open to a 15-minute chat? Thank you, ' + me;
      case 'sent': return 'Hi ' + f + ", following up on my note from earlier this week. I'd value 15 minutes to hear about your path at " + p.company + ', whenever suits you. Thank you, ' + me;
      case 'replied': return 'Thanks so much, ' + f + '. Would Tuesday or Thursday afternoon next week work for a 20-minute call? I can send an invite for whichever suits you.';
      case 'booked': return '1. How did you move into your role at ' + p.company + '?\n2. What do strong candidates show in interviews?\n3. Who else would you suggest I speak with?';
      default: return 'Hi ' + f + ', thank you again for your time. Your advice was really helpful, and I’ll follow up on the people you suggested. Best, ' + me;
    }
  };
  IA.MESSAGE_KIND = { suggested: 'LINKEDIN CONNECTION NOTE', sent: 'FOLLOW-UP MESSAGE', replied: 'REPLY TO BOOK A TIME', booked: 'CHAT PREP QUESTIONS', met: 'THANK-YOU NOTE' };
  IA.ACTIONS = { suggested: 'Mark note sent', sent: 'Mark as replied', replied: 'Mark chat booked', booked: 'Mark as met', met: '' };
  IA.linkedinSearch = (p) => 'https://www.linkedin.com/search/results/people/?keywords=' + encodeURIComponent(p.company + ' ' + (IA.state().user.school || ''));

  /* ---------- Weekly plan ---------- */
  IA.plan = function () {
    const s = IA.state();
    const p = s.prefs;
    const top = IA.weeklyJobs()[0];
    const contacts = IA.people().filter((x) => x.stage === 'suggested' || x.stage === 'sent').slice(0, Math.max(p.chats, 1));
    const names = contacts.map((c) => c.name + ' (' + c.company + ')').join(', ');
    const half = Math.ceil(p.jobs / 2);
    return [
      { id: 'mon', day: 'MON', title: 'Send ' + p.chats + ' LinkedIn note' + (p.chats === 1 ? '' : 's'), sub: names || 'Suggestions appear in People', minutes: 5 * p.chats, href: 'people.html' },
      { id: 'tue', day: 'TUE', title: 'Review ' + half + ' new roles', sub: 'Save the ones worth applying to', minutes: 30, href: 'jobs.html' },
      { id: 'wed', day: 'WED', title: 'Tailor your résumé', sub: top ? top.title : 'Pick a saved role', minutes: 45, href: 'polisher.html', cta: 'Open polisher' },
      { id: 'thu', day: 'THU', title: 'Book chats with anyone who replied', sub: 'A follow-up note is ready if someone hasn’t', minutes: 10, href: 'people.html', cta: 'Open People' },
      { id: 'fri', day: 'FRI', title: 'Review ' + (p.jobs - half) + ' more roles and apply to your top 2', sub: 'Your tailored résumé goes with each application', minutes: 60, href: 'tracker.html' }
    ];
  };
  IA.minutesLabel = (m) => (m >= 60 ? Math.round(m / 60) + ' hr' : m + ' min');

  /* ---------- Chrome ---------- */
  const NAV = [['dashboard', 'Dashboard', 'dashboard.html'], ['jobs', 'Jobs', 'jobs.html'], ['people', 'People', 'people.html'], ['polisher', 'Résumé', 'polisher.html'], ['tracker', 'Tracker', 'tracker.html']];
  IA.appHeader = function (active) {
    const s = IA.state();
    const nav = NAV.map(([id, label, href]) => '<a href="' + href + '"' + (id === active ? ' aria-current="page"' : '') + '>' + label + '</a>').join('');
    const banner = s.isDemo ? '<div class="demo-banner" role="note">You’re viewing demo data for a fictional student. Jobs are real public postings from the ' + IA.esc(IA.inventoryDate()) + ' inventory. <a href="register.html">Create your own plan</a></div>' : '';
    const html = '<a class="skip" href="#main">Skip to content</a>' + banner +
      '<header class="app-header"><div class="app-header__inner"><div class="app-header__left">' +
      '<a class="brand" href="index.html"><span class="brand__mark">' + IA.icon.mark + '</span>Internship Assistant</a>' +
      '<nav class="app-nav" aria-label="App">' + nav + '</nav></div>' +
      '<div class="app-header__right">' + IA.esc(IA.weekLabel()) + '<a class="avatar" href="settings.html" aria-label="Settings"' + (active === 'settings' ? ' aria-current="page"' : '') + '>' + IA.esc(IA.initials(s.user.name)) + '</a></div></div></header>';
    IA.$('#app-header').innerHTML = html;
  };
  const STEPS = ['Account', 'Résumé', 'Goals', 'Plan'];
  IA.flowHeader = function (step) {
    const items = STEPS.map((label, i) => {
      if (i < step - 1) return '<li class="is-done">' + IA.icon.check + label + '</li>';
      if (i === step - 1) return '<li aria-current="step">' + (i + 1) + ' · ' + label + '</li>';
      return '<li>' + (i + 1) + ' · ' + label + '</li>';
    }).join('');
    IA.$('#app-header').innerHTML = '<a class="skip" href="#main">Skip to content</a><header class="flow-header"><div class="flow-header__inner">' +
      '<a class="brand" href="index.html"><span class="brand__mark">' + IA.icon.mark + '</span>Internship Assistant</a>' +
      '<ol class="stepper" aria-label="Setup progress">' + items + '</ol>' +
      '<a class="exit" href="index.html">Save and exit</a></div></header>';
  };

  let toastTimer;
  IA.toast = function (msg) {
    let t = IA.$('.toast');
    if (!t) { t = document.createElement('div'); t.className = 'toast'; t.setAttribute('role', 'status'); document.body.appendChild(t); }
    t.textContent = msg; t.hidden = false;
    clearTimeout(toastTimer); toastTimer = setTimeout(() => { t.hidden = true; }, 2600);
  };
  IA.copy = function (text) {
    const done = () => IA.toast('Copied to clipboard');
    try {
      if (navigator.clipboard && window.isSecureContext) return navigator.clipboard.writeText(text).then(done, () => fallback(text, done));
    } catch (e) {}
    fallback(text, done);
  };
  function fallback(text, done) {
    const ta = document.createElement('textarea'); ta.value = text; ta.style.position = 'fixed'; ta.style.opacity = '0';
    document.body.appendChild(ta); ta.select();
    try { document.execCommand('copy'); done(); } catch (e) { IA.toast('Select the text and copy it manually'); }
    ta.remove();
  }
})();
