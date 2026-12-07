(function () {
  IA.flowHeader(4);
  const s = IA.state();
  const p = s.prefs;
  const mon = IA.monday();
  const sun = new Date(mon); sun.setDate(mon.getDate() + 6);
  const next = new Date(mon); next.setDate(mon.getDate() + 7);

  IA.$('#week').textContent = 'Step 4 of 4 · ' + IA.fmt(mon, { weekday: 'short', month: 'short', day: 'numeric' }) + ' – ' + IA.fmt(sun, { weekday: 'short', month: 'short', day: 'numeric' });
  IA.$('#title').textContent = 'Your first week, ' + IA.first(s.user.name);
  const goals = [p.industries.join(' and ').toLowerCase(), p.roles.join(' and ').toLowerCase(), p.locations.join(' and ')].filter(Boolean);
  IA.$('#lede').textContent = 'Built from your goals' + (goals.length ? ': ' + goals.join('; ') : '') + '. About ' + p.hours + ' hours in total.';
  IA.$('#t-chats').textContent = p.chats;
  IA.$('#t-chats-sub').textContent = 'notes drafted for ' + p.chats + ' alumni (fictional demo records)';
  IA.$('#t-jobs').textContent = p.jobs;

  const tasks = IA.plan();
  IA.$('#total-time').textContent = 'About ' + IA.minutesLabel(tasks.reduce((a, t) => a + t.minutes, 0)) + ' in total';
  IA.$('#tasks').innerHTML = tasks.map((t) =>
    '<li class="task"><span class="task__day">' + t.day + '</span><span class="task__text"><b>' + IA.esc(t.title) + '</b><small>' + IA.esc(t.sub) + '</small></span><span class="small muted">' + IA.minutesLabel(t.minutes) + '</span></li>').join('');
  IA.$('#next-plan').textContent = 'Your next plan arrives Monday, ' + IA.fmt(next) + '. It builds on what you finish this week and carries over anything left.';

  // API: POST /api/plans { weekOf } creates the plan server-side.
  IA.$('#start').addEventListener('click', () => IA.save((st) => { st.onboarded = true; st.tasksDone = {}; }));
})();
