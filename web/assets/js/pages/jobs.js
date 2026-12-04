(function () {
  IA.appHeader('jobs');
  const PAGE = 12;
  const params = new URLSearchParams(location.search);
  let tab = params.get('tab') || 'week';
  let query = '';
  let shown = PAGE;
  let selected = params.get('job');

  IA.$('#kicker').textContent = IA.weekLabel().toUpperCase() + ' · INVENTORY ' + IA.inventoryDate().toUpperCase();
  const p = IA.state().prefs;
  IA.$('#goal-chips').innerHTML = '<span class="muted">From your goals:</span>' +
    p.industries.concat(p.roles, p.locations).map((g) => '<span class="chip chip--outline">' + IA.esc(g) + '</span>').join('') +
    '<a href="settings.html#goals" style="text-decoration: none; margin-left: 4px;">Edit goals</a>';

  function source() {
    const st = IA.state();
    let rows = tab === 'week' ? IA.weeklyJobs() : tab === 'saved' ? IA.rankedJobs().filter((j) => st.saved[j.id]) : IA.rankedJobs();
    if (query) {
      const q = query.toLowerCase();
      rows = rows.filter((j) => (j.title + ' ' + j.company + ' ' + j.location).toLowerCase().includes(q));
    }
    return rows;
  }
  function tabs() {
    const st = IA.state();
    const counts = { week: IA.weeklyJobs().length, saved: Object.keys(st.saved).length, all: IA.inventoryCount() };
    IA.$$('#tabs [data-tab]').forEach((b) => {
      b.setAttribute('aria-selected', String(b.dataset.tab === tab));
      b.textContent = { week: 'This week', saved: 'Saved', all: 'All roles' }[b.dataset.tab] + ' · ' + counts[b.dataset.tab];
    });
  }
  function card(j) {
    const why = j.reasons.filter((r) => r.ok).map((r) => r.text.replace(/^.*?: /, '')).slice(0, 2).join(' · ') || 'Outside your goals; shown for completeness';
    return '<button type="button" class="job-card" data-job="' + IA.esc(j.id) + '" aria-pressed="' + (j.id === selected) + '">' + IA.logoTile(j, 44) +
      '<span class="job-card__body"><span class="job-card__top"><span class="job-card__title">' + IA.esc(j.title) + '</span><span class="badge ' + IA.fitClass(j.fit) + '">' + j.fit + '</span></span>' +
      '<span class="job-card__meta">' + IA.esc(IA.companyLabel(j)) + ' · ' + IA.esc(j.location) + '</span>' +
      '<span class="job-card__why"><span>Why:</span> ' + IA.esc(why) + '</span>' +
      '<span class="row" style="gap: 6px; margin-top: 2px;"><span class="badge">Sponsorship: ' + IA.esc(j.sponsorship) + '</span><span class="badge">Deadline: ' + IA.esc(j.deadline) + '</span>' +
      (IA.state().saved[j.id] ? '<span class="badge badge--positive">Saved</span>' : '') + '</span></span></button>';
  }
  function list() {
    const rows = source();
    if (!selected || !rows.find((j) => j.id === selected)) selected = rows[0] && rows[0].id;
    IA.$('#list').innerHTML = rows.length ? rows.slice(0, shown).map(card).join('') :
      '<div class="empty"><h3>' + (tab === 'saved' ? 'No saved roles yet' : 'No roles match your search') + '</h3>' + (tab === 'saved' ? 'Save roles from This week or All roles to track them here.' : 'Try another word or clear the search.') + '</div>';
    IA.$('#sentinel').textContent = !rows.length ? '' : shown < rows.length ? 'Loading more roles…' : 'End of list · ' + rows.length + ' role' + (rows.length === 1 ? '' : 's');
    detail();
  }
  function detail() {
    const st = IA.state();
    const j = IA.job(selected);
    const box = IA.$('#detail');
    if (!j) { box.innerHTML = '<div class="card__section muted">Select a role to see the details.</div>'; return; }
    const saved = !!st.saved[j.id];
    const people = IA.people().filter((x) => x.company === j.company);
    box.innerHTML =
      '<div class="card__section"><div class="detail-head">' + IA.logoTile(j, 56) + '<div style="min-width: 0;"><div class="detail-head__company">' + IA.esc(IA.companyLabel(j)) + ' · ' + IA.esc(j.location) + '</div><div class="detail-head__title">' + IA.esc(j.title) + '</div></div></div>' +
      '<div class="row" style="margin-top: 18px;"><a class="btn btn--primary" style="flex: 1;" href="polisher.html?job=' + encodeURIComponent(j.id) + '">Tailor résumé</a>' +
      '<button type="button" class="btn" style="flex: 1;" id="save" aria-pressed="' + saved + '">' + (saved ? 'Saved to tracker ✓' : 'Save to tracker') + '</button>' +
      (j.url ? '<a class="btn btn--ghost" href="' + IA.esc(j.url) + '" target="_blank" rel="noopener noreferrer">Original posting ↗</a>' : '') + '</div></div>' +
      '<div class="card__section"><div class="label" style="margin-bottom: 12px;">Why this fits you</div>' +
      j.reasons.map((r) => '<div class="reason"><span class="reason__icon' + (r.ok ? '' : ' reason__icon--note') + '" aria-hidden="true">' + (r.ok ? '✓' : '!') + '</span><span>' + IA.esc(r.text) + '</span></div>').join('') +
      '<p class="small muted" style="margin-top: 8px;">Fit is an estimate from your goals and the posting title.</p></div>' +
      '<div class="card__section"><div class="label" style="margin-bottom: 12px;">What the posting says</div><div class="fact-grid">' +
      '<div class="fact"><div class="fact__k">Sponsorship</div><div class="fact__v">' + IA.esc(j.sponsorship) + '</div></div>' +
      '<div class="fact"><div class="fact__k">Experience</div><div class="fact__v">' + IA.esc(j.experience) + '</div></div>' +
      '<div class="fact"><div class="fact__k">Due date</div><div class="fact__v">' + IA.esc(j.deadline) + '</div></div></div>' +
      (j.evidence && !/^not stated/i.test(j.evidence) ? '<div class="quote">' + IA.esc(j.evidence) + '</div>' : '') +
      (j.mbaEvidence ? '<div class="quote">Eligibility evidence: ' + IA.esc(j.mbaEvidence) + '</div>' : '') +
      '<p class="small muted" style="margin-top: 12px;">Source: ' + IA.esc(j.source) + (j.checked ? ' · checked ' + IA.esc(IA.fmt(j.checked)) : '') + (j.verification ? ' · ' + IA.esc(j.verification) : '') + '</p></div>' +
      '<div class="card__section"><div class="row" style="justify-content: space-between; margin-bottom: 12px;"><span class="label">People here</span><span class="small muted">Fictional records</span></div>' +
      (people.length ? people.map((x) => '<div class="person-line"><span class="initials">' + IA.initials(x.name) + '</span><span style="flex: 1;"><b>' + IA.esc(x.name + ', ' + x.cls) + '</b><br><span class="muted">' + IA.esc(x.title) + ' · ' + IA.STAGE_NAMES[x.stage] + '</span></span><a href="people.html?person=' + x.id + '" style="text-decoration: none;">Open</a></div>').join('')
        : '<p class="small muted">No alumni on file for this employer yet.</p>') + '</div>';
    IA.$('#save').addEventListener('click', () => {
      // API: POST or DELETE /api/applications/:jobId
      IA.save((s) => { if (s.saved[j.id]) delete s.saved[j.id]; else s.saved[j.id] = { status: 'Saved', resume: 'Base v1', applied: '', next: 'Review the posting' }; });
      IA.toast(IA.state().saved[j.id] ? 'Saved to your tracker' : 'Removed from your tracker');
      tabs(); list();
    });
  }

  IA.$('#list').addEventListener('click', (e) => {
    const b = e.target.closest('[data-job]');
    if (!b) return;
    selected = b.dataset.job;
    IA.$$('#list [data-job]').forEach((x) => x.setAttribute('aria-pressed', String(x === b)));
    detail();
    if (window.innerWidth < 1000) IA.$('#detail').scrollIntoView({ behavior: 'smooth', block: 'start' });
  });
  IA.$('#tabs').addEventListener('click', (e) => {
    const b = e.target.closest('[data-tab]');
    if (!b) return;
    tab = b.dataset.tab; shown = PAGE; selected = null;
    tabs(); list();
  });
  let t;
  IA.$('#q').addEventListener('input', (e) => { clearTimeout(t); t = setTimeout(() => { query = e.target.value.trim(); shown = PAGE; selected = null; list(); }, 150); });

  // Infinite scroll: load the next batch when the sentinel comes into view.
  if ('IntersectionObserver' in window) {
    const sentinel = IA.$('#sentinel');
    const io = new IntersectionObserver((entries) => {
      if (entries[0].isIntersecting && shown < source().length) {
        shown += PAGE; list();
        io.unobserve(sentinel); io.observe(sentinel); // re-check in case the sentinel is still visible
      }
    }, { rootMargin: '300px' });
    io.observe(sentinel);
  } else {
    shown = Infinity;
  }

  tabs(); list();
})();
