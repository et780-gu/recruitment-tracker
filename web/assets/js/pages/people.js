(function () {
  IA.appHeader('people');
  const STAGES = ['suggested', 'sent', 'replied', 'booked', 'met'];
  let selected = new URLSearchParams(location.search).get('person') || 'priya';

  function goal() {
    const st = IA.state();
    const booked = IA.people().filter((p) => p.stage === 'booked' || p.stage === 'met').length;
    IA.$('#chat-goal').innerHTML = '<div class="goal-tile__top"><span>Coffee chats this week</span><b>' + booked + ' / ' + st.prefs.chats + '</b></div>' +
      '<div class="bar"><span style="width: ' + Math.min(100, st.prefs.chats ? (booked / st.prefs.chats) * 100 : 0) + '%"></span></div>';
  }
  function board() {
    const people = IA.people();
    IA.$('#board').innerHTML = STAGES.map((stage) => {
      const col = people.filter((p) => p.stage === stage);
      return '<section class="board__col" aria-label="' + IA.STAGE_NAMES[stage] + '"><div class="board__col-head">' + IA.STAGE_NAMES[stage] + '<span>' + col.length + '</span></div><div class="board__cards">' +
        (col.map((p) => '<button type="button" class="kcard" data-person="' + p.id + '" aria-pressed="' + (p.id === selected) + '">' +
          '<span class="row" style="gap: 10px; flex-wrap: nowrap;"><span class="initials" style="width: 32px; height: 32px;">' + IA.initials(p.name) + '</span><span style="min-width: 0;"><b style="display: block; font-size: 13px;">' + IA.esc(p.name) + '</b><span class="small muted">' + IA.esc(p.company) + '</span></span></span>' +
          '<span class="small muted" style="font-size: 12px;">' + IA.esc(p.meta) + '</span></button>').join('') || '<p class="small muted" style="padding: 8px 4px;">Nobody here yet</p>') +
        '</div></section>';
    }).join('');
  }
  function detail() {
    const st = IA.state();
    const p = IA.people().find((x) => x.id === selected) || IA.people()[0];
    selected = p.id;
    const isPrep = p.stage === 'booked';
    const roles = IA.rankedJobs().filter((j) => j.company === p.company).length;
    IA.$('#detail').innerHTML =
      '<div class="card__section"><div class="row" style="gap: 14px; flex-wrap: nowrap;"><span class="initials initials--lg">' + IA.initials(p.name) + '</span><div><h2>' + IA.esc(p.name) + '</h2><div class="small muted">' + IA.esc(p.title + ' · ' + p.company + ' · ' + p.cls) + '</div></div></div>' +
      '<div class="row" style="margin-top: 14px; gap: 6px;"><span class="badge badge--positive">' + IA.STAGE_NAMES[p.stage] + '</span><span class="badge">' + roles + ' open role' + (roles === 1 ? '' : 's') + ' at ' + IA.esc(p.company) + '</span></div>' +
      '<p class="small" style="margin-top: 14px; color: var(--body);"><b>Why ' + IA.esc(IA.first(p.name)) + ':</b> ' + IA.esc(p.why) + '</p></div>' +
      '<div class="card__section"><div class="template"><div class="template__head"><span class="template__kind">' + IA.MESSAGE_KIND[p.stage] + '</span><span class="template__count" id="count"></span></div>' +
      '<label class="sr-only" for="msg">' + (isPrep ? 'Prep questions' : 'Message') + '</label><textarea id="msg" rows="5"></textarea></div>' +
      '<div class="row" style="margin-top: 12px;"><button type="button" class="btn btn--primary" id="copy">' + (isPrep ? 'Copy questions' : 'Copy message') + '</button>' +
      '<a class="btn" href="' + IA.esc(IA.linkedinSearch(p)) + '" target="_blank" rel="noopener noreferrer">Find on LinkedIn ↗</a>' +
      (IA.ACTIONS[p.stage] ? '<button type="button" class="btn btn--ghost" id="advance">' + IA.ACTIONS[p.stage] + '</button>' : '') + '</div>' +
      '<p class="small muted" style="margin-top: 10px;">You send every message yourself. We never post on your behalf.</p></div>' +
      '<div class="card__section"><div class="label" style="margin-bottom: 12px;">History</div>' +
      p.history.map(([d, t]) => '<div class="row small" style="flex-wrap: nowrap; gap: 12px; margin-bottom: 10px;"><span class="kicker" style="width: 74px; font-size: 11px;">' + IA.esc(d) + '</span><span>' + IA.esc(t) + '</span></div>').join('') +
      '<label class="field" style="margin-top: 8px;">Your notes<textarea id="notes" rows="3" placeholder="What did you learn? Who did they suggest you meet?"></textarea></label></div>';

    const msg = IA.$('#msg');
    msg.value = IA.message(p);
    const count = () => {
      const el = IA.$('#count');
      if (isPrep) { el.textContent = ''; return; }
      el.textContent = msg.value.length + ' / 300';
      el.classList.toggle('is-over', msg.value.length > 300);
    };
    count();
    msg.addEventListener('input', () => { count(); IA.save((s) => { s.messages[p.id + ':' + p.stage] = msg.value; }); });
    IA.$('#copy').addEventListener('click', () => IA.copy(msg.value));
    const notes = IA.$('#notes');
    notes.value = st.notes[p.id] || '';
    notes.addEventListener('input', () => IA.save((s) => { s.notes[p.id] = notes.value; })); // API: PATCH /api/contacts/:id { notes }
    const adv = IA.$('#advance');
    if (adv) adv.addEventListener('click', () => {
      const next = IA.advance(p.id); // API: PATCH /api/contacts/:id { stage }
      IA.toast(p.name + ' moved to ' + IA.STAGE_NAMES[next]);
      render();
    });
  }
  function render() { goal(); board(); detail(); }

  IA.$('#board').addEventListener('click', (e) => {
    const b = e.target.closest('[data-person]');
    if (!b) return;
    selected = b.dataset.person;
    render();
    if (window.innerWidth < 1000) IA.$('#detail').scrollIntoView({ behavior: 'smooth', block: 'start' });
  });
  render();
})();
