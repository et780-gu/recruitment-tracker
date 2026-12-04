/*
 * DEMO DATA. Everything in this file is fictional: the student, the alumni,
 * the résumé and the messages. Companies named here are real employers that
 * appear in the public job inventory; the people attached to them are invented.
 * Never replace these records with real student or alumni data.
 */
window.IA_DEMO = {
  user: {
    name: 'Alex Rivera',
    email: 'alex.rivera@school.edu',
    program: 'MBA',
    grad: 'May 2027',
    goal: 'internship',
    school: 'Georgetown McDonough'
  },

  prefs: {
    chats: 3,
    jobs: 10,
    hours: '5–8',
    sponsor: 'No',
    who: 'Alumni from my school',
    industries: ['Fintech', 'Venture capital'],
    roles: ['Strategy and BizOps', 'Investing and VC'],
    locations: ['New York', 'DC area']
  },

  resume: {
    fileName: 'Alex_Rivera_Resume_Base.pdf',
    pages: 1,
    education: [
      { degree: 'MBA', school: 'Georgetown University, McDonough School of Business', date: 'May 2027' },
      { degree: 'BA, Economics', school: 'State University', date: '2018' }
    ],
    experience: [
      { id: 'fund', title: 'MBA Fellow', org: 'Student Venture Fund', dates: '2025 – present', bullet: 'Screens early-stage deals and writes investment memos' },
      { id: 'northwind', title: 'Senior Analyst, Strategy and Operations', org: 'Northwind Advisors', dates: '2021 – 2025', bullet: 'Market-entry and pricing work for fintech and payments clients' },
      { id: 'contoso', title: 'Analyst, Corporate Finance', org: 'Contoso Bank', dates: '2018 – ?', bullet: 'Built operating models and supported budgeting for two business units', flag: 'We couldn’t read the end date. Please add it.' }
    ],
    skills: ['Excel', 'SQL', 'Stakeholder management', 'Market sizing', 'Financial modeling', 'Due diligence', 'Spanish (fluent)']
  },

  /* Polisher suggestions only reword or reorder what the résumé already says.
     A suggestion that needs a new fact inserts a placeholder for the student. */
  suggestions: [
    { id: 's1', type: 'REORDER', title: 'Put the venture fund role first', why: 'It is your closest match to investing roles, so a recruiter should see it first.' },
    { id: 's2', type: 'REWORD', title: 'Start the Northwind bullet with an action', why: 'Same facts, clearer ownership. Accept only if it describes your work accurately.',
      target: 'northwind', before: 'Market-entry and pricing work for fintech and payments clients', after: 'Delivered market-entry and pricing analyses for fintech and payments clients' },
    { id: 's3', type: 'NEEDS YOUR INPUT', title: 'Add how many deals you have screened', why: 'A number makes the fund work concrete. We add a placeholder; you fill in the real figure.',
      target: 'fund', before: 'Screens early-stage deals and writes investment memos', after: 'Screen [add number] early-stage deals and write an investment memo for each' },
    { id: 's4', type: 'REORDER', title: 'Lead your skills with modeling and diligence', why: 'These match what finance and investing roles emphasize most.',
      skills: ['Financial modeling', 'Due diligence', 'Market sizing', 'SQL', 'Excel', 'Stakeholder management', 'Spanish (fluent)'] }
  ],

  /* Fictional alumni. stage: suggested | sent | replied | booked | met */
  people: [
    { id: 'priya', name: 'Priya Nair', cls: "MSF '23", title: 'Analyst', company: 'Robinhood', stage: 'suggested', meta: 'Suggested this week',
      why: 'She started in corporate finance like you, and Robinhood has roles that match your goals.', history: [['This week', 'Suggested for this week']] },
    { id: 'daniel', name: 'Daniel Park', cls: "MBA '23", title: 'Strategy Manager', company: 'Lyft', stage: 'suggested', meta: 'Suggested this week',
      why: 'He works in strategy, your top target role, at a company with open internships.', history: [['This week', 'Suggested for this week']] },
    { id: 'sam', name: 'Sam Okafor', cls: "MS '21", title: 'Data Science Manager', company: 'Pinterest', stage: 'suggested', meta: 'Suggested this week',
      why: 'Pinterest has a master’s internship. A conversation can tell you whether it is worth applying.', history: [['This week', 'Suggested for this week']] },
    { id: 'maya', name: 'Maya Chen', cls: "MBA '22", title: 'Operations', company: 'Formlabs', stage: 'sent', meta: 'Sent Monday · follow up Friday',
      why: 'Formlabs has an operations MBA role. No reply yet, so a short follow-up is suggested.', history: [['Mon', 'Connection note sent'], ['Mon', 'Suggested for this week']] },
    { id: 'jordan', name: 'Jordan Ellis', cls: "MBA '24", title: 'Senior Associate', company: 'Robinhood', stage: 'replied', meta: 'Replied yesterday',
      why: 'He replied and offered to chat next week.', history: [['Tue', 'Replied: happy to chat next week'], ['Mon', 'Connection note sent']] },
    { id: 'chris', name: 'Chris Morgan', cls: "MBA '21", title: 'Product Lead', company: 'Airbnb', stage: 'booked', meta: 'Chat next Tuesday, 4:00 PM',
      why: 'You booked a chat. Here are questions to prepare.', history: [['Last week', 'Chat booked'], ['Last week', 'Replied'], ['Last week', 'Connection note sent']] },
    { id: 'nadia', name: 'Nadia Rahman', cls: "MBA '20", title: 'Director, Strategy', company: 'Pinterest', stage: 'met', meta: 'Met last week · thank-you due',
      why: 'You met last week. A short thank-you keeps the door open.', history: [['Last week', 'Coffee chat'], ['2 weeks ago', 'Chat booked']] }
  ],

  /* Demo tracker entries, matched to real inventory postings by title text. */
  applications: [
    { match: 'Investment Analyst MBA Intern, Robinhood Ventures', status: 'Saved', resume: 'Tailoring', next: 'Apply by Friday (your plan)' },
    { match: 'Global Operations MBA Intern', status: 'Saved', resume: 'Base v1', next: 'Hear back from Maya Chen first' },
    { match: 'Finance and Strategy Intern', status: 'Applied', resume: 'Base v1', applied: 'Dec 4', next: 'Check status in two weeks' },
    { match: 'Corporate Treasury Operations Intern', status: 'Applied', resume: 'Base v1', applied: 'Dec 2', next: 'Ask Jordan Ellis about the team' }
  ]
};
