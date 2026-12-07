(function () {
  IA.appHeader('dashboard');
  const s = IA.state();
  if (!s.onboarded) { location.replace('upload.html'); return; }

  const now = new Date();
  const hour = now.getHours();
  IA.$('#today').textContent = IA.fmt(now, { weekday: 'long', month: 'short', day: 'numeric' }).toUpperCase() + ' · ' + IA.weekLabel().toUpperCase();
  IA.$('#greeting').textContent = (hour < 12 ? 'Good morning, ' : hour < 18 ? 'Good afternoon, ' : 'Good evening, ') + IA.first(s.user.name);

  function goals() {
    const st = IA.state();
    const people = IA.people();
    const booked = people.filter((p) => p.stage === 'booked' || p.stage === 'met').length;
    const saved = Object.keys(st.saved).length;
    const tiles = [
      ['Coffee chats booked', booked, st.prefs.chats],
      ['Roles saved', saved, st.prefs.jobs],
      ['Résumés tailored', st.tailored ? 1 : 0, 1]
    ];
    IA.$('#goals').innerHTML = tiles.map(([label, v, max]) =>
      '<div class="goal-tile"><div class="goal-tile__top"><span>' + label + '</span><b>' + v + ' / ' + max + '</b></div>' +
      '<div class="bar" role="progressbar" aria-label="' + label + '" aria-valuemin="0" aria-valuemax="' + max + '" aria-valuenow="' + Math.min(v, max) + '"><span style="width: ' + Math.min(100, max ? (v / max) * 100 : 0) + '%"></span></div></div>').join('');
  }

  function tasks() {
    const st = IA.state();
    const list = IA.plan();
    const todayIdx = Math.min(4, Math.max(0, (new Date().getDay() + 6) % 7));
    IA.$('#done-count').textContent = list.filter((t) => st.tasksDone[t.id]).length + ' of ' + list.length + ' done';
    IA.$('#tasks').innerHTML = list.map((t, i) => {
      const done = !!st.tasksDone[t.id];
      return '<div class="task' + (done ? ' is-done' : '') + (i === todayIdx && !done ? ' is-today' : '') + '">' +
        '<button type="button" class="task__box" role="checkbox" aria-checked="' + done + '" aria-label="' + IA.esc(t.title) + '" data-task="' + t.id + '"><span style="color: #fff;">' + IA.icon.check + '</span></button>' +
        '<span class="task__day">' + t.day + '</span>' +
        '<span class="task__text"><b>' + IA.esc(t.title) + '</b><small>' + IA.esc(t.sub) + '</small></span>' +
        (t.cta && !done ? '<a class="btn btn--primary btn--sm" href="' + t.href + '">' + t.cta + '</a>' : '') + '</div>';
    }).join('');
  }
  IA.$('#tasks').addEventListener('click', (e) => {
    const b = e.target.closest('[data-task]');
    if (!b) return;
    // API: PUT /api/plans/current/tasks/:id { done }
    IA.save((st) => { st.tasksDone[b.dataset.task] = !st.tasksDone[b.dataset.task]; });
    tasks();
    IA.$('[data-task="' + b.dataset.task + '"]').focus();
  });

  function roles() {
    const st = IA.state();
    const weekly = IA.weeklyJobs();
    IA.$('#see-all').textContent = 'See all ' + weekly.length;
    IA.$('#roles').innerHTML = weekly.slice(0, 4).map((j) => {
      const saved = !!st.saved[j.id];
      return '<div class="task" style="flex-wrap: wrap; align-items: center;">' + IA.logoTile(j, 44) +
        '<span style="flex: 1 1 260px; min-width: 0;"><b style="display: block; font-size: 15px;">' + IA.esc(j.title) + '</b>' +
        '<span class="small muted">' + IA.esc(IA.companyLabel(j)) + ' · ' + IA.esc(j.location) + '</span>' +
        '<span class="row" style="gap: 6px; margin-top: 8px;"><span class="badge ' + IA.fitClass(j.fit) + '">' + j.fit + '</span><span class="badge">Sponsorship: ' + IA.esc(j.sponsorship) + '</span><span class="badge">Deadline: ' + IA.esc(j.deadline) + '</span></span></span>' +
        '<span class="row"><a class="btn btn--sm" href="polisher.html?job=' + encodeURIComponent(j.id) + '">Tailor résumé</a>' +
        '<button type="button" class="btn btn--sm" data-save="' + IA.esc(j.id) + '" aria-pressed="' + saved + '">' + (saved ? 'Saved ✓' : 'Save') + '</button></span></div>';
    }).join('') || '<div class="empty" style="margin: 16px;">No roles match yet. Try widening your goals in Settings.</div>';
  }
  IA.$('#roles').addEventListener('click', (e) => {
    const b = e.target.closest('[data-save]');
    if (!b) return;
    const id = b.dataset.save;
    // API: POST /api/applications { jobId, status: "Saved" }
    IA.save((st) => { if (st.saved[id]) delete st.saved[id]; else st.saved[id] = { status: 'Saved', resume: 'Base v1', applied: '', next: 'Review the posting' }; });
    roles(); goals();
    IA.toast(IA.state().saved[id] ? 'Saved to your tracker' : 'Removed from your tracker');
  });

  let current = null;
  function people() {
    const list = IA.people().filter((p) => ['suggested', 'sent', 'replied'].includes(p.stage)).slice(0, 3);
    if (!current || !list.find((p) => p.id === current)) current = list[0] && list[0].id;
    IA.$('#people').innerHTML = list.map((p) => {
      const tone = { suggested: 'badge--positive', replied: 'badge--green', sent: '' }[p.stage];
      return '<button type="button" class="person-btn" data-person="' + p.id + '" aria-pressed="' + (p.id === current) + '">' +
        '<span class="initials">' + IA.initials(p.name) + '</span>' +
        '<span style="flex: 1; min-width: 0;"><b style="display: block; font-size: 14px;">' + IA.esc(p.name) + ' <span class="muted" style="font-weight: 400;">· ' + IA.esc(p.cls) + '</span></b><span class="small muted">' + IA.esc(p.title + ', ' + p.company) + '</span></span>' +
        '<span class="badge ' + tone + '">' + IA.STAGE_NAMES[p.stage] + '</span></button>';
    }).join('') || '<p class="small muted" style="padding: 12px;">Everyone this week has been contacted. New suggestions arrive Monday.</p>';
    const p = list.find((x) => x.id === current);
    IA.$$('#why, .template, #copy, #linkedin, #advance').forEach((el) => { el.hidden = !p; });
    if (!p) return;
    IA.$('#why').innerHTML = '<b>Why ' + IA.esc(IA.first(p.name)) + ':</b> ' + IA.esc(p.why);
    IA.$('#kind').textContent = IA.MESSAGE_KIND[p.stage];
    IA.$('#msg').value = IA.message(p);
    IA.$('#linkedin').href = IA.linkedinSearch(p);
    IA.$('#advance').textContent = IA.ACTIONS[p.stage];
    count();
  }
  function count() {
    const n = IA.$('#msg').value.length;
    const el = IA.$('#count');
    el.textContent = n + ' / 300';
    el.classList.toggle('is-over', n > 300);
  }
  IA.$('#people').addEventListener('click', (e) => { const b = e.target.closest('[data-person]'); if (b) { current = b.dataset.person; people(); } });
  IA.$('#msg').addEventListener('input', () => {
    count();
    const p = IA.people().find((x) => x.id === current);
    IA.save((st) => { st.messages[p.id + ':' + p.stage] = IA.$('#msg').value; });
  });
  IA.$('#copy').addEventListener('click', () => IA.copy(IA.$('#msg').value));
  IA.$('#advance').addEventListener('click', () => {
    // API: PATCH /api/contacts/:id { stage }
    const next = IA.advance(current);
    IA.toast('Moved to ' + IA.STAGE_NAMES[next]);
    people(); goals();
  });

  const top = IA.weeklyJobs()[0];
  IA.$('#polish-text').innerHTML = top ? IA_DEMO.suggestions.length + ' suggestions are ready to tailor your résumé for <b style="color: #fff;">' + IA.esc(top.title) + '</b>.' : 'Save a role to get tailoring suggestions.';
  IA.$('#base-name').textContent = s.resume ? s.resume.fileName : 'Not uploaded';
  IA.$('#tailored').textContent = s.tailored ? '1 version' : 'None yet';

  goals(); tasks(); roles(); people();
})();
