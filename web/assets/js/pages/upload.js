(function () {
  IA.flowHeader(2);
  const R = IA_DEMO.resume;
  const input = IA.$('#file');
  const zone = IA.$('#dropzone');
  const err = IA.$('#file-error');

  IA.$('#education').innerHTML = R.education.map((e) =>
    '<div class="resume-line"><span><b>' + IA.esc(e.degree) + '</b> · ' + IA.esc(e.school) + '</span><span class="muted">' + IA.esc(e.date) + '</span></div>').join('');
  IA.$('#experience').innerHTML = R.experience.map((x) => {
    const body = '<div class="resume-line"><span><b>' + IA.esc(x.title) + '</b> · ' + IA.esc(x.org) + '</span><span class="' + (x.flag ? '' : 'muted') + '" style="' + (x.flag ? 'color: var(--amber-text); font-weight: 500;' : '') + '">' + IA.esc(x.dates) + '</span></div>' +
      '<div class="small" style="color: ' + (x.flag ? 'var(--amber-text)' : 'var(--secondary)') + '; margin-top: 4px;">' + IA.esc(x.flag || x.bullet) + '</div>';
    return x.flag ? '<div class="flag">' + body + '</div>' : '<div>' + body + '</div>';
  }).join('');
  IA.$('#skills').innerHTML = R.skills.map((s) => '<span class="chip">' + IA.esc(s) + '</span>').join('');

  function show(file) {
    IA.$('#file-row').hidden = !file;
    if (!file) return;
    IA.$('#file-name').textContent = file.fileName;
    IA.$('#file-type').textContent = /\.docx$/i.test(file.fileName) ? 'DOCX' : 'PDF';
    IA.$('#file-meta').textContent = file.size ? Math.max(1, Math.round(file.size / 1024)) + ' KB · ready' : 'Sample résumé';
  }
  show(IA.state().resume);

  function accept(file) {
    err.hidden = true;
    if (!file) return;
    if (!/\.(pdf|docx)$/i.test(file.name)) { err.textContent = 'Choose a PDF or DOCX file.'; err.hidden = false; return; }
    if (file.size > 5 * 1024 * 1024) { err.textContent = 'Choose a file smaller than 5 MB.'; err.hidden = false; return; }
    // API: POST /api/resume (multipart) -> returns the parsed profile shown on the right.
    // The file itself is not stored in the browser; only its name and size.
    const meta = { fileName: file.name, size: file.size, uploadedAt: new Date().toISOString() };
    IA.save((s) => { s.resume = meta; });
    show(meta);
    IA.toast('Résumé added');
  }
  input.addEventListener('change', () => accept(input.files[0]));
  IA.$('#replace').addEventListener('click', () => input.click());
  ['dragenter', 'dragover'].forEach((t) => zone.addEventListener(t, (e) => { e.preventDefault(); zone.classList.add('is-over'); }));
  ['dragleave', 'drop'].forEach((t) => zone.addEventListener(t, (e) => { e.preventDefault(); zone.classList.remove('is-over'); }));
  zone.addEventListener('drop', (e) => accept(e.dataTransfer.files[0]));

  IA.$('#continue').addEventListener('click', () => {
    if (!IA.state().resume) IA.save((s) => { s.resume = { fileName: R.fileName, demo: true }; });
  });
})();
