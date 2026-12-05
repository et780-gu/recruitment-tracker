(function () {
  IA.appHeader('settings');
  const s = IA.state();

  const form = IA.$('#profile-form');
  ['name', 'email', 'program', 'goal'].forEach((k) => { form[k].value = s.user[k] || ''; });
  form.addEventListener('submit', (e) => {
    e.preventDefault();
    if (!form.reportValidity()) return;
    // API: PATCH /api/me { name, email, program, goal }
    IA.save((st) => { ['name', 'email', 'program', 'goal'].forEach((k) => { st.user[k] = form[k].value.trim(); }); });
    IA.appHeader('settings');
    IA.toast('Profile saved');
  });

  const p = s.prefs;
  const join = (a) => (a.length ? a.join(', ') : 'Any');
  IA.$('#goal-list').innerHTML = [
    ['Coffee chats per week', p.chats], ['Roles per week', p.jobs], ['Time each week', p.hours + ' hours'],
    ['Industries', join(p.industries)], ['Role functions', join(p.roles)], ['Locations', join(p.locations)],
    ['Visa sponsorship needed', p.sponsor], ['Suggest first', p.who]
  ].map(([k, v]) => '<div class="kv"><dt>' + k + '</dt><dd>' + IA.esc(v) + '</dd></div>').join('');

  const tailoredJob = s.tailored && IA.job(s.tailored.jobId);
  IA.$('#resume-list').innerHTML =
    '<div class="file-row" style="flex-wrap: wrap;"><span class="file-row__icon">' + (s.resume && /\.docx$/i.test(s.resume.fileName) ? 'DOCX' : 'PDF') + '</span><span style="flex: 1 1 220px;"><b>Base résumé</b><br><span class="small muted">' + IA.esc(s.resume ? s.resume.fileName : 'Not uploaded yet') + ' · every tailored version starts here</span></span><a class="btn btn--sm" href="upload.html">Replace</a></div>' +
    (tailoredJob ? '<div class="file-row" style="flex-wrap: wrap;">' + IA.logoTile(tailoredJob, 44) + '<span style="flex: 1 1 220px;"><b>' + IA.esc(tailoredJob.title) + '</b><br><span class="small muted">Tailored · ' + s.tailored.accepted.length + ' suggestions applied</span></span><a class="btn btn--sm" href="polisher.html?job=' + encodeURIComponent(tailoredJob.id) + '">Open</a></div>'
      : '<p class="small muted">No tailored versions yet. Open the <a href="polisher.html">Résumé polisher</a> to make one.</p>');

  const NOTES = [
    ['weekly', 'Weekly plan', 'Email every Monday at 7:00 AM with your plan for the week'],
    ['matches', 'New strong matches', 'A short daily email when a strong-fit role appears'],
    ['deadlines', 'Deadline reminders', '3 days before a confirmed deadline on a saved role'],
    ['followups', 'Follow-up nudges', 'When someone hasn’t replied after 4 days']
  ];
  IA.$('#note-list').innerHTML = NOTES.map(([id, t, d]) =>
    '<label class="switch"><span style="flex: 1;"><b style="display: block; font-size: 14px;">' + t + '</b><span class="small muted">' + d + '</span></span><input type="checkbox" data-note="' + id + '"' + (s.notifications[id] ? ' checked' : '') + '></label>').join('');
  IA.$('#note-list').addEventListener('change', (e) => {
    const id = e.target.dataset.note;
    if (!id) return;
    IA.save((st) => { st.notifications[id] = e.target.checked; }); // API: PATCH /api/me/notifications
    IA.toast(e.target.checked ? 'Turned on' : 'Turned off');
  });

  IA.$('#download').addEventListener('click', () => {
    const blob = new Blob([JSON.stringify(IA.state(), null, 2)], { type: 'application/json' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob); a.download = 'internship-assistant-data.json';
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  });
  IA.$('#delete').addEventListener('click', () => { IA.$('#confirm').hidden = false; IA.$('#confirm-no').focus(); });
  IA.$('#confirm-no').addEventListener('click', () => { IA.$('#confirm').hidden = true; IA.$('#delete').focus(); });
  IA.$('#confirm-yes').addEventListener('click', () => { IA.reset(); location.href = 'index.html'; }); // API: DELETE /api/me
})();
