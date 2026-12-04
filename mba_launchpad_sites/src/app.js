const view = document.querySelector('#view');
const status = document.querySelector('#status');
const account = document.querySelector('#account');
const industries = ['Consulting', 'Finance', 'Technology', 'Healthcare', 'Consumer goods', 'Operations', 'General management'];
const blank = { industry: 'Consulting', applications: 5, networking: 4, jobs: 3, chats: 2 };
let data;
let demo = false;
let goalsDraft;

function escapeHtml(input) {
  return String(input ?? '').replace(/[&<>"']/g, char => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'})[char]);
}
async function request(path, options) {
  const response = await fetch(path, options);
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || 'Something went wrong. Please try again.');
  return result;
}
function json(method, body) {
  return { method, headers: {'Content-Type':'application/json'}, body: JSON.stringify(body) };
}
function tell(message = '') { status.textContent = message; }
function dateLabel(day) {
  return new Intl.DateTimeFormat('en-US', { dateStyle: 'full', timeZone: 'UTC' }).format(new Date(day + 'T12:00:00Z'));
}
function mast(kicker, title, description) {
  return `<header class="mast"><p class="eyebrow">${kicker}</p><h1>${title}</h1><p>${description}</p></header>`;
}
function currentRoute() {
  const route = location.hash.slice(1);
  return ['today','goals','resume'].includes(route) ? route : 'today';
}
function render() {
  if (!data) return;
  const route = currentRoute();
  for (const link of document.querySelectorAll('[data-nav]')) {
    if (link.dataset.nav === route) link.setAttribute('aria-current','page');
    else link.removeAttribute('aria-current');
  }
  account.innerHTML = demo ? '<strong>Demo workspace</strong><button id="exit">Exit demo</button>' :
    data.signedIn ? `<strong>${escapeHtml(data.email)}</strong><button id="demo">Try demo</button>` :
    '<a href="/signin-with-chatgpt" target="_top">Sign in with ChatGPT</a><button id="demo">Try demo</button>';
  document.querySelector('#demo')?.addEventListener('click', async () => {
    try { data = await request('/api/demo'); demo = true; render(); }
    catch (error) { tell(error.message); }
  });
  document.querySelector('#exit')?.addEventListener('click', () => location.reload());
  if (route === 'goals') goals();
  else if (route === 'resume') resume();
  else today();
  view.setAttribute('aria-busy','false');
}
function today() {
  if (!data.profile) {
    view.innerHTML = mast('MBA RECRUITING', 'Make your next move.', 'Set your recruiting goals and build a daily routine for applications and coffee chats.') +
      `<section class="hero"><div><p class="eyebrow">GET STARTED</p><h2>Build your recruiting plan</h2><p>Pick a target industry, set a weekly pace, and review your résumé.</p>${data.signedIn ? '<a class="button" href="#goals">Set my goals</a>' : '<a class="button" href="/signin-with-chatgpt" target="_top">Sign in with ChatGPT</a>'}</div></section>`;
    return;
  }
  const items = [...data.jobs, ...data.chats];
  const done = items.filter(item => data.completed.includes(item.id)).length;
  view.innerHTML = mast(dateLabel(data.day), 'Today’s recruiting plan', `${escapeHtml(data.profile.industry)} recruiting · ${data.profile.applications} applications per week`) +
    `<section class="hero"><div><p class="eyebrow">DAILY PROGRESS</p><h2>${done === items.length && done > 0 ? 'Plan complete' : 'One step closer'}</h2><p>Open each lead, then mark the action complete here.</p></div><div class="progress"><strong>${done} / ${items.length}</strong><span>Actions complete</span><progress value="${done}" max="${items.length || 1}" aria-label="Daily actions complete"></progress></div></section>
    <div class="columns">${list('Job applications', data.jobs, 'View posting')}${list('Coffee chats', data.chats, 'Find contacts')}</div>
    <p class="note">Job leads come from the ${escapeHtml(data.inventoryDay)} inventory snapshot. Confirm openings on the source site. Coffee chat links open LinkedIn people searches.</p>`;
  for (const checkbox of view.querySelectorAll('input[type=checkbox]')) checkbox.addEventListener('change', async () => {
    const id = checkbox.value;
    const complete = checkbox.checked;
    const controls = [...view.querySelectorAll('input[type=checkbox]')];
    controls.forEach(control => control.disabled = true);
    try {
      if (demo) data.completed = complete ? [...data.completed,id] : data.completed.filter(key => key !== id);
      else data = await request('/api/progress', json('PUT', { id, complete, day: data.day }));
      if (currentRoute() === 'today') today();
      tell(complete ? 'Action marked complete.' : 'Action marked incomplete.');
    } catch (error) {
      checkbox.checked = !complete;
      controls.forEach(control => control.disabled = false);
      tell(error.message);
    }
  });
}
function list(title, items, action) {
  const done = items.filter(item => data.completed.includes(item.id)).length;
  return `<section class="card"><header><h2>${title}</h2><span class="pill">${done} of ${items.length}</span></header>${items.map(item => {
    const checked = data.completed.includes(item.id);
    return `<article class="row ${checked ? 'done' : ''}"><input type="checkbox" value="${escapeHtml(item.id)}" aria-label="Mark ${escapeHtml(item.title)} complete" ${checked ? 'checked' : ''}><div><h3>${escapeHtml(item.title)}</h3><p>${escapeHtml(item.company)}</p><a href="${escapeHtml(item.url)}" target="_blank" rel="noopener noreferrer">${action}</a></div></article>`;
  }).join('') || '<p>No leads available.</p>'}</section>`;
}
function goals() {
  if (!data.signedIn && !demo) return today();
  const profile = goalsDraft || data.profile || blank;
  const onboarding = !data.profile;
  view.innerHTML = mast(onboarding ? 'STEP 1 OF 2' : 'YOUR PREFERENCES', 'Recruiting goals', 'Choose a focus and set a pace you can keep.') +
    `<form id="goals" class="card form">
    <label>Target industry<select name="industry">${industries.map(name => `<option ${profile.industry === name ? 'selected' : ''}>${name}</option>`).join('')}</select></label>
    <div class="fields">${number('Weekly applications','applications',1,50,profile)}${number('Networking importance (1–5)','networking',1,5,profile)}${number('Daily job posts','jobs',1,10,profile)}${number('Daily coffee chats','chats',0,8,profile)}</div>
    <div class="actions"><button class="button">${onboarding ? 'Continue to résumé' : 'Save goals'}</button></div></form>`;
  view.querySelector('form').addEventListener('submit', async event => {
    event.preventDefault();
    const values = Object.fromEntries(new FormData(event.target));
    for (const key of ['applications','networking','jobs','chats']) values[key] = Number(values[key]);
    if (onboarding) { goalsDraft = values; location.hash = 'resume'; return; }
    await saveGoals(values, event.submitter);
  });
}
function number(label, name, min, max, profile) {
  return `<label>${label}<input required type="number" name="${name}" min="${min}" max="${max}" value="${profile[name]}"></label>`;
}
async function saveGoals(profile, button) {
  button.disabled = true;
  try {
    data = await request('/api/' + (demo ? 'demo' : 'profile'), json('PUT', profile));
    goalsDraft = null;
    location.hash = 'today';
    tell('Goals saved.');
  } catch (error) {
    tell(error.message);
    button.disabled = false;
  }
}
function resume() {
  if (!data.signedIn && !demo) return today();
  const onboarding = !data.profile;
  if (onboarding && !goalsDraft) return goals();
  const industry = (goalsDraft || data.profile).industry;
  view.innerHTML = mast(onboarding ? 'STEP 2 OF 2' : 'APPLICATION TOOLKIT', 'Résumé review', `Prepare a résumé for ${escapeHtml(industry.toLowerCase())} recruiting.`) +
    `<section class="card form">
      <h2>Review a draft</h2>
      <form class="form" style="padding:0" id="review"><label>Upload PDF or TXT<input type="file" name="resume" accept=".pdf,.txt" required></label>
      ${demo ? '<p>Demo feedback uses a sample checklist.</p>' : data.ai ? '<label class="choice"><input type="checkbox" required> Send this draft to OpenAI for feedback.</label>' : '<p>OpenAI feedback is unavailable until an API key is configured. You can still use the review checklist.</p>'}
      <div><button class="button">Review draft</button></div></form>
      <div id="feedback" class="feedback" hidden></div>
      <h2>Save a revised copy</h2>
      <form class="form" style="padding:0" id="upload"><label>Revised résumé<input type="file" name="resume" accept=".pdf,.txt" required></label>
      <div class="actions"><button class="button secondary">Save résumé</button>${!demo && data.resume ? '<a class="button secondary" href="/api/resume">Download saved résumé</a>' : ''}</div></form>
      <p id="saved">${data.resume ? 'Saved: ' + escapeHtml(data.resume) : 'No revised résumé saved yet.'}</p>
      ${onboarding ? '<div class="actions"><a class="button secondary" href="#goals">Back to goals</a><button class="button" id="finish">Finish setup</button></div>' : ''}
    </section>`;
  view.querySelector('#review').addEventListener('submit', async event => {
    event.preventDefault();
    const button = event.submitter;
    button.disabled = true;
    try {
      const form = new FormData(event.target);
      form.set('industry', industry);
      const result = !demo && data.ai ? await request('/api/review', {method:'POST',body:form}) : {
        feedback: `Checklist for ${industry}\n\n• Place your strongest relevant accomplishment near the top.\n• Show the scope and outcome of your work with accurate numbers.\n• Use clear action verbs and check that your dates and titles are consistent.\n• Compare your skills to the job description and keep every claim factual.`
      };
      const output = view.querySelector('#feedback');
      if (output) { output.textContent = result.feedback; output.hidden = false; }
      tell('Review ready.');
    } catch (error) { tell(error.message); }
    finally { button.disabled = false; }
  });
  view.querySelector('#upload').addEventListener('submit', async event => {
    event.preventDefault();
    const button = event.submitter;
    button.disabled = true;
    const form = new FormData(event.target);
    try {
      const result = demo ? {name: form.get('resume').name} : await request('/api/resume', {method:'PUT',body:form});
      data.resume = result.name;
      if (currentRoute() === 'resume') resume();
      tell(demo ? 'Demo résumé selected for this session.' : 'Revised résumé saved.');
    } catch (error) { tell(error.message); }
    finally { button.disabled = false; }
  });
  view.querySelector('#finish')?.addEventListener('click', event => saveGoals(goalsDraft, event.currentTarget));
}
addEventListener('hashchange', () => { tell(); render(); view.querySelector('h1')?.scrollIntoView({block:'start'}); });
try { data = await request('/api/state'); render(); }
catch (error) { view.setAttribute('aria-busy','false'); view.textContent = error.message; }
