(function () {
  const fromSettings = new URLSearchParams(location.search).get('from') === 'settings';
  if (fromSettings) {
    IA.appHeader('settings');
    IA.$('.kicker').textContent = 'Settings · goals and targets';
    IA.$('#continue').textContent = 'Save goals';
    IA.$('#continue').href = 'settings.html#goals';
    IA.$('.link-back').href = 'settings.html#goals';
    IA.$('.link-back').textContent = '← Cancel';
  } else {
    IA.flowHeader(3);
  }
  const prefs = IA.clone(IA.state().prefs);
  const SINGLE = {
    jobs: [5, 10, 20, 30],
    hours: ['2–4', '5–8', '9+'],
    sponsor: ['Yes', 'No', 'Prefer not to say'],
    who: ['Alumni from my school', 'Anyone in my target roles']
  };

  function renderSingle(box) {
    const key = box.dataset.single;
    box.innerHTML = SINGLE[key].map((v) =>
      '<button type="button" class="toggle toggle--square" role="radio" aria-checked="' + (prefs[key] === v) + '" data-v="' + IA.esc(v) + '">' + IA.esc(v) + '</button>').join('');
  }
  function renderMulti(box) {
    const key = box.dataset.multi;
    const max = Number(box.dataset.max);
    box.innerHTML = IA.OPTIONS[key].map((v) => {
      const on = prefs[key].includes(v);
      const full = !on && prefs[key].length >= max;
      return '<button type="button" class="toggle" aria-pressed="' + on + '"' + (full ? ' disabled title="You can pick up to ' + max + '"' : '') + ' data-v="' + IA.esc(v) + '">' + IA.esc(v) + '</button>';
    }).join('');
  }
  function summary() {
    const join = (a) => (a.length ? a.join(', ') : 'Any');
    IA.$('#chats').textContent = prefs.chats;
    IA.$('#s-chats').textContent = prefs.chats;
    IA.$('#s-jobs').textContent = prefs.jobs;
    IA.$('#s-ind').textContent = join(prefs.industries);
    IA.$('#s-roles').textContent = join(prefs.roles);
    IA.$('#s-loc').textContent = join(prefs.locations);
    IA.$('#s-hours').textContent = prefs.hours + ' hours';
    const strong = window.IA_JOBS.jobs.filter((j) => IA.score(j, prefs).score >= 3).length;
    IA.$('#s-match').textContent = strong + ' good or strong fits out of ' + IA.inventoryCount();
    const minutes = prefs.chats * 45 + prefs.jobs * 6 + 45;
    const cap = { '2–4': 240, '5–8': 480, '9+': 900 }[prefs.hours];
    IA.$('#s-note').textContent = minutes > cap
      ? 'This plan needs about ' + Math.round(minutes / 60) + ' hours, more than the time you chose. Consider fewer coffee chats or roles.'
      : 'This plan needs about ' + Math.max(1, Math.round(minutes / 60)) + ' hours. We allow about 45 minutes per coffee chat, including prep and a thank-you note.';
  }
  function renderAll() {
    IA.$$('[data-single]').forEach(renderSingle);
    IA.$$('[data-multi]').forEach(renderMulti);
    summary();
  }

  document.addEventListener('click', (e) => {
    const b = e.target.closest('button[data-v]');
    if (!b) return;
    const box = b.parentNode;
    const single = box.dataset.single;
    const multi = box.dataset.multi;
    if (single) prefs[single] = single === 'jobs' ? Number(b.dataset.v) : b.dataset.v;
    if (multi) {
      const v = b.dataset.v;
      prefs[multi] = prefs[multi].includes(v) ? prefs[multi].filter((x) => x !== v) : prefs[multi].concat(v);
    }
    renderAll();
    const again = IA.$('[data-v="' + CSS.escape(b.dataset.v) + '"]', box);
    if (again) again.focus();
  });
  IA.$('#chats-dec').addEventListener('click', () => { prefs.chats = Math.max(0, prefs.chats - 1); summary(); });
  IA.$('#chats-inc').addEventListener('click', () => { prefs.chats = Math.min(10, prefs.chats + 1); summary(); });

  const save = () => IA.save((s) => { s.prefs = prefs; }); // API: PUT /api/preferences
  IA.$('#continue').addEventListener('click', () => { save(); if (fromSettings) IA.toast('Goals saved'); });
  IA.goalsSave = save;
  renderAll();
})();
