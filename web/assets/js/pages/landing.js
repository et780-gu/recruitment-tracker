(function () {
  const jobs = window.IA_JOBS.jobs;
  const counts = {};
  jobs.forEach((j) => { if (j.company !== 'Not stated') counts[j.company] = (counts[j.company] || 0) + 1; });
  const named = Object.keys(counts);

  IA.$('#stat-count').textContent = jobs.length;
  IA.$('#stat-employers').textContent = named.length;
  IA.$('#stat-date').textContent = window.IA_JOBS.updatedAt ? IA.fmt(window.IA_JOBS.updatedAt) : 'Not stated';

  // Employers with a curated logo first, then by number of listings.
  const withLogo = {};
  jobs.forEach((j) => { if (j.logo) withLogo[j.company] = j.logo; });
  const top = named.sort((a, b) => (!!withLogo[b] - !!withLogo[a]) || counts[b] - counts[a]).slice(0, 16);
  const tile = (name) => '<div class="emp">' + IA.logoTile({ company: name, logo: withLogo[name] || '' }, 44) +
    '<span><b>' + IA.esc(name) + '</b><span class="small">' + counts[name] + ' listing' + (counts[name] === 1 ? '' : 's') + '</span></span></div>';
  const half = Math.ceil(top.length / 2);
  const a = top.slice(0, half).map(tile).join('');
  const b = top.slice(half).map(tile).join('');
  // Each track holds its list twice so the -50% loop is seamless.
  IA.$('#row-a').innerHTML = a + a;
  IA.$('#row-b').innerHTML = b + b;
  IA.$$('#row-a .emp, #row-b .emp').forEach((el, i, all) => { if (i >= all.length / 2) el.setAttribute('aria-hidden', 'true'); });

  const star = '<svg width="56" height="56" viewBox="0 0 56 56" fill="none" stroke="#2B4CFF" stroke-width="3" aria-hidden="true"><path d="M28 4v48M4 28h48M11 11l34 34M45 11L11 45"/></svg>';
  const words = ['Roles that fit', 'Coffee chats', 'Résumé edits', 'Follow-ups'];
  const band = words.map((w) => '<span>' + IA.esc(w) + star + '</span>').join('');
  IA.$('#band').innerHTML = band + band;

  IA.$('#demo-link').addEventListener('click', () => IA.reset());
})();
