(function () {
  const form = IA.$('#register');
  const error = IA.$('#error');

  IA.$('#sso').addEventListener('click', () => IA.toast('School sign-in connects when the back end is ready'));
  IA.$('#demo').addEventListener('click', () => IA.reset());

  form.addEventListener('submit', (event) => {
    event.preventDefault();
    const data = new FormData(form);
    const problems = [];
    if (!String(data.get('name')).trim()) problems.push('Enter your full name.');
    if (!form.email.checkValidity()) problems.push('Enter a valid school email.');
    if (String(data.get('password')).length < 12) problems.push('Use a password of at least 12 characters.');
    if (problems.length) { error.textContent = problems.join(' '); error.hidden = false; return; }

    // API: POST /api/auth/register { name, email, program, grad, goal, password }
    // The password is sent to the server only; it is never written to local storage.
    IA.reset({
      isDemo: false,
      onboarded: false,
      user: {
        name: String(data.get('name')).trim(),
        email: String(data.get('email')).trim(),
        program: data.get('program'),
        grad: data.get('grad'),
        goal: data.get('goal'),
        school: IA.state().user.school
      },
      resume: null,
      prefs: { chats: 3, jobs: 10, hours: '5–8', sponsor: 'Prefer not to say', who: 'Alumni from my school', industries: [], roles: [], locations: [] },
      tasksDone: {},
      saved: {},
      people: {},
      messages: {},
      polisher: { accepted: [], skipped: [] }
    });
    location.href = 'upload.html';
  });
})();
