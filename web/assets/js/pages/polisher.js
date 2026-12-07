(function () {
  IA.appHeader('polisher');
  const R = IA_DEMO.resume;
  const S = IA_DEMO.suggestions;
  const st0 = IA.state();
  const choices = IA.rankedJobs().filter((j) => st0.saved[j.id]).concat(IA.weeklyJobs()).filter((j, i, a) => a.findIndex((x) => x.id === j.id) === i);
  let jobId = new URLSearchParams(location.search).get('job') || (choices[0] && choices[0].id);
  if (jobId && !choices.find((j) => j.id === jobId) && IA.job(jobId)) choices.unshift(IA.job(jobId));

  IA.$('#role').innerHTML = choices.map((j) => '<option value="' + IA.esc(j.id) + '"' + (j.id === jobId ? ' selected' : '') + '>' + IA.esc(j.title + ' · ' + IA.companyLabel(j)) + '</option>').join('');
  IA.$('#role').addEventListener('change', (e) => { jobId = e.target.value; history.replaceState(null, '', '?job=' + encodeURIComponent(jobId)); header(); });

  function header() {
    const j = IA.job(jobId);
    IA.$('#logo').innerHTML = j ? IA.logoTile(j, 56) : '';
    IA.$('#role-title').textContent = j ? j.title + (j.company !== 'Not stated' ? ', ' + j.company : '') : 'Choose a role to tailor for';
  }
  const has = (id) => IA.state().polisher.accepted.includes(id);

  function paper() {
    const fund = R.experience.find((x) => x.id === 'fund');
    const nw = R.experience.find((x) => x.id === 'northwind');
    const cb = R.experience.find((x) => x.id === 'contoso');
    const order = has('s1') ? [fund, nw, cb] : [nw, cb, fund];
    const bullet = (x) => {
      const s = S.find((y) => y.target === x.id && has(y.id));
      const cls = s ? (s.type === 'NEEDS YOUR INPUT' ? 'is-ask' : 'is-changed') : '';
      const num = IA.state().polisher.number;
      const text = s ? (s.id === 's3' && num ? s.after.replace('[add number]', num) : s.after) : x.bullet;
      return '<div class="resume-bullet ' + (s && s.id === 's3' && num ? 'is-changed' : cls) + '"><span>•</span><span>' + IA.esc(text) + '</span></div>';
    };
    const skills = has('s4') ? S.find((y) => y.id === 's4').skills : R.skills;
    const u = IA.state().user;
    IA.$('#paper').innerHTML =
      '<div class="resume-paper__name"><b>' + IA.esc((IA.state().isDemo ? 'Alex Rivera' : u.name).toUpperCase()) + '</b><div class="small" style="color: var(--body); margin-top: 4px;">' + IA.esc(IA.state().isDemo ? 'alex.rivera@school.edu' : u.email) + '</div></div>' +
      '<h4>EDUCATION</h4>' + R.education.map((e) => '<div class="resume-line"><span><b>' + IA.esc(e.school) + '</b>, ' + IA.esc(e.degree) + '</span><span>' + IA.esc(e.date) + '</span></div>').join('') +
      '<h4>EXPERIENCE</h4>' + order.map((x) => '<div style="margin-bottom: 14px; padding: 6px 8px; margin-inline: -8px; border-radius: 6px;" class="' + (x.id === 'fund' && has('s1') ? 'is-changed' : '') + '">' +
        '<div class="resume-line"><span><b>' + IA.esc(x.org) + '</b>, ' + IA.esc(x.title) + '</span><span class="' + (x.flag ? 'is-ask' : '') + '">' + IA.esc(x.flag ? '2018 – [add end date]' : x.dates) + '</span></div>' + bullet(x) + '</div>').join('') +
      '<h4>SKILLS</h4><div class="' + (has('s4') ? 'is-changed' : '') + '" style="padding: 2px 4px; border-radius: 4px;">' + skills.map(IA.esc).join(' · ') + '</div>';
  }

  function suggestions() {
    const st = IA.state();
    IA.$('#progress').textContent = 'From your base résumé · ' + st.polisher.accepted.length + ' of ' + S.length + ' suggestions applied';
    IA.$('#suggestions').innerHTML = S.map((s) => {
      const ok = st.polisher.accepted.includes(s.id);
      const skipped = st.polisher.skipped.includes(s.id);
      return '<div class="sugg' + (ok ? ' is-applied' : '') + '"><div class="row" style="justify-content: space-between;"><span class="sugg__type' + (s.type === 'NEEDS YOUR INPUT' ? ' sugg__type--ask' : '') + '">' + s.type + '</span><span class="small muted">' + (ok ? 'Applied' : skipped ? 'Skipped' : '') + '</span></div>' +
        '<h3 style="margin-top: 8px; font-size: 15px;">' + IA.esc(s.title) + '</h3><p class="small" style="color: var(--secondary); margin-top: 4px;">' + IA.esc(s.why) + '</p>' +
        (s.id === 's3' && ok ? '<label class="field" style="margin-top: 12px;">How many deals have you screened?<input type="number" min="1" max="999" id="deal-count" value="' + IA.esc(st.polisher.number || '') + '" placeholder="Enter the real number"><span class="hint">Only enter a figure you can back up in an interview.</span></label>' : '') +
        (s.before ? '<div class="diff"><div class="before"><span>BEFORE</span>' + IA.esc(s.before) + '</div><div class="after"><span style="color: var(--signal-strong);">AFTER</span>' + IA.esc(s.after) + '</div></div>' : '') +
        '<div class="row" style="margin-top: 14px;"><button type="button" class="btn btn--sm ' + (ok ? 'btn--signal' : 'btn--primary') + '" data-accept="' + s.id + '" aria-pressed="' + ok + '">' + (ok ? 'Applied ✓' : 'Accept') + '</button>' +
        '<button type="button" class="btn btn--sm" data-skip="' + s.id + '">' + (ok ? 'Undo' : skipped ? 'Skipped' : 'Skip') + '</button></div></div>';
    }).join('');
  }

  IA.$('#suggestions').addEventListener('click', (e) => {
    const a = e.target.closest('[data-accept]');
    const k = e.target.closest('[data-skip]');
    if (!a && !k) return;
    const id = (a || k).dataset.accept || (a || k).dataset.skip;
    IA.save((s) => {
      const acc = new Set(s.polisher.accepted), sk = new Set(s.polisher.skipped);
      if (a) { acc.add(id); sk.delete(id); }
      else if (acc.has(id)) acc.delete(id);
      else sk.add(id);
      s.polisher = { accepted: Array.from(acc), skipped: Array.from(sk), number: s.polisher.number || '' };
    });
    suggestions(); paper();
    const again = IA.$('[data-' + (a ? 'accept' : 'skip') + '="' + id + '"]');
    if (again) again.focus();
  });

  IA.$('#save').addEventListener('click', () => {
    const j = IA.job(jobId);
    if (!j) { IA.toast('Choose a role first'); return; }
    const pol = IA.state().polisher;
    if (pol.accepted.includes('s3') && !pol.number) { IA.toast('Enter the real number of deals, or undo that suggestion'); const f = IA.$('#deal-count'); if (f) f.focus(); return; }
    // API: POST /api/resumes/tailored { jobId, acceptedSuggestionIds }
    IA.save((s) => {
      s.tailored = { jobId: j.id, accepted: s.polisher.accepted.slice(), savedAt: new Date().toISOString() };
      const label = 'Tailored · ' + (j.company !== 'Not stated' ? j.company : 'this role');
      s.saved[j.id] = Object.assign({ status: 'Saved', applied: '', next: 'Apply with your tailored résumé' }, s.saved[j.id], { resume: label });
      s.tasksDone.wed = true;
    });
    IA.toast('Tailored version saved and linked in your tracker');
  });
  IA.$('#suggestions').addEventListener('input', (e) => {
    if (e.target.id !== 'deal-count') return;
    const v = e.target.value.replace(/[^0-9]/g, '').slice(0, 3);
    IA.save((s) => { s.polisher.number = v; });
    paper();
  });
  IA.$('#print').addEventListener('click', () => window.print());

  header(); suggestions(); paper();
})();
