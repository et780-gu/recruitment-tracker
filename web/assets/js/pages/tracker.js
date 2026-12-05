(function () {
  IA.appHeader('tracker');
  const STATUSES = ['Saved', 'Applied', 'Interviewing', 'Offer', 'Closed'];
  const TONE = { Saved: '', Applied: 'badge--positive', Interviewing: 'badge--green', Offer: 'badge--green', Closed: '' };
  let filter = 'All';
  if (IA.state().user.goal === 'fulltime') IA.$('#kicker').textContent = 'Full-time roles';

  function rows() {
    const st = IA.state();
    return Object.keys(st.saved).map((id) => {
      const job = IA.job(id);
      return job ? Object.assign({ job }, st.saved[id]) : null; // a job that left the inventory keeps its record server-side
    }).filter(Boolean);
  }
  function render() {
    const all = rows();
    IA.$('#tiles').innerHTML = ['All'].concat(STATUSES).map((s) => {
      const n = s === 'All' ? all.length : all.filter((r) => r.status === s).length;
      return '<button type="button" class="status-tile" aria-pressed="' + (s === filter) + '" data-filter="' + s + '"><b>' + n + '</b><span>' + (s === 'All' ? 'All roles' : s) + '</span></button>';
    }).join('');
    const shown = all.filter((r) => filter === 'All' || r.status === filter);
    IA.$('#rows').innerHTML = shown.map((r) => {
      const j = r.job;
      return '<tr><td><span class="row" style="flex-wrap: nowrap; gap: 12px;">' + IA.logoTile(j, 36) + '<span><b style="display: block;">' + IA.esc(j.title) + '</b><span class="small muted">' + IA.esc(IA.companyLabel(j)) + ' · ' + IA.esc(j.location) + '</span></span></span></td>' +
        '<td><label class="sr-only" for="st-' + IA.esc(j.id) + '">Status</label><select id="st-' + IA.esc(j.id) + '" data-status="' + IA.esc(j.id) + '">' + STATUSES.map((s) => '<option' + (s === r.status ? ' selected' : '') + '>' + s + '</option>').join('') + '</select></td>' +
        '<td>' + IA.esc(r.resume || '—') + '</td><td style="white-space: nowrap;">' + IA.esc(r.applied || '—') + '</td><td>' + IA.esc(r.next || '—') + '</td>' +
        '<td><span class="badge">' + IA.esc(j.deadline) + '</span></td>' +
        '<td><span class="row" style="flex-wrap: nowrap;">' + (j.url ? '<a class="btn btn--sm btn--ghost" href="' + IA.esc(j.url) + '" target="_blank" rel="noopener noreferrer" aria-label="Open posting for ' + IA.esc(j.title) + '">Posting ↗</a>' : '') +
        '<button type="button" class="btn btn--sm btn--ghost" data-remove="' + IA.esc(j.id) + '" aria-label="Remove ' + IA.esc(j.title) + '">Remove</button></span></td></tr>';
    }).join('');
    const empty = IA.$('#empty');
    empty.hidden = shown.length > 0;
    empty.innerHTML = all.length ? 'Nothing at this stage yet. When you move a role here, it shows up in this list.' : '<h3>No roles tracked yet</h3>Save roles from <a href="jobs.html">Jobs</a> and they appear here.';
    const confirmed = all.filter((r) => r.job.deadline && r.job.deadline !== 'Not stated').length;
    IA.$('#reminder').textContent = confirmed
      ? 'We remind you 3 days before each confirmed deadline. ' + confirmed + ' of your roles has a confirmed deadline.'
      : 'We remind you 3 days before a confirmed deadline. None of your saved roles has a confirmed deadline yet, so check each posting directly.';
  }

  IA.$('#tiles').addEventListener('click', (e) => { const b = e.target.closest('[data-filter]'); if (b) { filter = b.dataset.filter; render(); } });
  IA.$('#rows').addEventListener('change', (e) => {
    const sel = e.target.closest('[data-status]');
    if (!sel) return;
    // API: PATCH /api/applications/:jobId { status }
    IA.save((s) => {
      const r = s.saved[sel.dataset.status];
      r.status = sel.value;
      if (sel.value === 'Applied' && !r.applied) { r.applied = IA.fmt(new Date()); r.next = 'Check status in two weeks'; }
    });
    IA.toast('Status updated to ' + sel.value);
    render();
  });
  IA.$('#rows').addEventListener('click', (e) => {
    const b = e.target.closest('[data-remove]');
    if (!b) return;
    IA.save((s) => { delete s.saved[b.dataset.remove]; }); // API: DELETE /api/applications/:jobId
    IA.toast('Removed from your tracker');
    render();
  });
  render();
})();
