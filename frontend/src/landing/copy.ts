export const landingRoutes = {
  home: '/',
  screening: '/screening',
  register: '/register',
  login: '/login',
  hospitals: '/hospitals',
  fyp2: '/fyp2',
} as const;

export const taglineOptions = [
  'Screen the slide. Understand the result. Find care nearby.',
  'From slide to next step — AI screening that guides you to care.',
  'A second look at oral tissue, and a clear path to care.',
] as const;

export const copy = {
  brand: 'OSCC Health Intelligence',
  homeLabel: 'OSCC Health Intelligence, home',
  prototypeLine: 'Research prototype — not a medical device',
  nav: {
    label: 'Page sections',
    sheet: 'Menu',
    open: 'Open menu',
    close: 'Close menu',
    links: [
      { label: 'How it works', href: '#how' },
      { label: 'Results', href: '#results' },
      { label: 'Features', href: '#features' },
      { label: 'Safety', href: '#safety' },
      { label: 'Team', href: '#team' },
    ],
    login: { label: 'Log in', href: landingRoutes.login },
    action: { label: 'Try the model', href: landingRoutes.screening },
  },
  hero: {
    titleLines: ['Screen the slide.', 'Understand the result.', 'Find care nearby.'],
    subtitle:
      'Upload an H&E histopathology image of oral tissue. Our model screens it for signs of oral squamous cell carcinoma (OSCC), shows what it looked at, and helps you take the next step towards a doctor.',
    primary: { label: 'Try the model', href: landingRoutes.screening },
    secondary: { label: 'Sign up', href: landingRoutes.register },
    artLabel: 'Drawn illustration of a stained tissue slide (not patient data)',
    artCaption: 'Illustration only — drawn art, not patient data',
    artSteps: ['Upload', 'Screening', 'Explanation', 'Nearest care'],
  },
  how: {
    kicker: 'How it works',
    title: 'Four calm steps, from image to care.',
    text: 'The same guided flow every time, written in plain language.',
    steps: [
      {
        title: 'Upload',
        text: 'Choose an H&E-stained histopathology image of oral tissue — the pink and purple slide images a lab produces.',
      },
      {
        title: 'AI screening',
        text: 'Our trained model returns a probability and one of three outcomes: OSCC suspected, inconclusive or non-OSCC. Each outcome is shown with a label and an icon, never by colour alone.',
      },
      {
        title: 'Explanation',
        text: 'A heat map highlights the regions that most influenced the model, so the result can be discussed with a doctor rather than simply accepted.',
      },
      {
        title: 'Nearest care',
        text: 'See nearby facilities and open directions in Google Maps. Only your location rounded to 2 decimal places is kept.',
      },
    ],
  },
  results: {
    kicker: 'Research results',
    title: 'Measured on images the models never saw.',
    text: 'Test-set AUC-ROC with 95% confidence intervals, read from the saved research run folders. Higher is better; 1.000 is perfect separation.',
    loading: 'Loading results…',
    datasetHeading: 'Dataset',
    datasetUnavailable:
      'Dataset counts are not available because no research report has been synced.',
    datasetStats: {
      images: 'H&E images kept after removing duplicates',
      train: 'Training images',
      val: 'Validation images',
      test: 'Test images',
    },
    imageHeading: 'Image models',
    imageCaption: 'Image models (CNN and ViT): test AUC-ROC with 95% CI',
    tabularHeading: 'Tabular models',
    tabularCaption:
      'Tabular models on features measured from the same images: test AUC-ROC with 95% CI',
    columns: { model: 'Model', family: 'Family', auc: 'Test AUC-ROC [95% CI]', range: 'Interval' },
    notYetRun: 'not yet run',
    selected: 'Selected',
    runnerUp: 'Runner-up',
    selectionTitle: 'Which model is used, and how sure we are',
    selectionRule:
      'ViT-B/16 is selected by the rule in our design document: the highest test AUC-ROC, with recall as the tie-breaker.',
    selectionSignificance:
      'Its difference from EfficientNet-B0 is not statistically significant: with one training seed, the two cannot be told apart.',
    selectionCaveat:
      'Because the choice is made on the test set, its test score is an optimistic estimate. FYP-II repeats training with three seeds before the final choice.',
    sampleNote:
      'These are sample numbers for reviewing the layout only. Real results appear here once the research report is synced.',
    tabularSuffix: ' (tabular)',
  },
  features: {
    kicker: 'Features',
    title: 'What works today, and what comes next.',
    nowHeading: 'Available now',
    nextHeading: 'Coming in FYP-II',
    nextBadge: 'Coming in FYP-II',
    now: [
      {
        title: 'Screening on the model page',
        text: 'Upload an image and see the outcome, its probability and the threshold that produced it.',
      },
      {
        title: 'Model comparison',
        text: 'See CNN, ViT and tabular models side by side, with their research metrics.',
      },
      {
        title: 'Guided assistant',
        text: 'Step-by-step help through results and next steps. It never diagnoses or suggests doses.',
      },
      {
        title: 'Nearest-care hand-off',
        text: 'Open directions to a nearby facility in Google Maps in one tap.',
      },
      {
        title: 'Accounts',
        text: 'Sign up and log in to use the guided flow.',
      },
    ],
    next: [
      {
        title: 'Hospital ranking with Google Places',
        text: 'Rank nearby oncology and ENT facilities by distance and relevance.',
      },
      {
        title: 'Appointments',
        text: 'Request and keep track of appointments with a facility.',
      },
      {
        title: 'Prescription extraction',
        text: 'Read medicine names from a prescription photo, checked by you before anything is saved.',
      },
      {
        title: 'Email reminders',
        text: 'Medication reminders delivered by email at the times you set.',
      },
    ],
  },
  safety: {
    kicker: 'Safety & privacy',
    title: 'Careful by design.',
    disclaimerHeading: 'Not a diagnosis',
    points: [
      {
        title: 'Your images stay with our model',
        text: 'Images are processed by our own screening model and are never sent to the chat assistant.',
      },
      {
        title: 'Location kept coarse',
        text: 'Only coordinates rounded to 2 decimal places are stored — roughly a neighbourhood, not an address.',
      },
      {
        title: 'No clinical claims',
        text: 'Results are research outputs from a student project, not clinical claims. Metrics on this page are read from the research report, or clearly marked as sample data.',
      },
    ],
  },
  team: {
    kicker: 'Team & supervisors',
    title: 'Who built it.',
    text: 'A Final Year Project at FAST-NU Karachi — FYP-I, 2026–27.',
    studentsHeading: 'Students',
    supervisorsHeading: 'Supervisors',
    students: ['Muhammad Mudassir Bhatti', 'Shahryar', 'Zaid Bin Naveed'],
    supervisors: [
      { name: 'Miss Rubab Manzar', role: 'Supervisor' },
      { name: 'Miss Alina Arshad', role: 'Co-supervisor' },
    ],
    studentRole: 'Student',
    institution: 'FAST-NU Karachi',
  },
  cta: {
    kicker: 'Try it',
    titleLines: ['See how the screening', 'works for yourself.'],
    text: 'Run the model on an image, or create an account to follow the full guided flow.',
    primary: { label: 'Try the model', href: landingRoutes.screening },
    secondary: { label: 'Sign up', href: landingRoutes.register },
  },
  footer: {
    tagline:
      'AI screening of oral squamous cell carcinoma in H&E histopathology images, with a guided path to care.',
    columns: [
      {
        title: 'Product',
        links: [
          { label: 'Home', href: landingRoutes.home },
          { label: 'Try the model', href: landingRoutes.screening },
          { label: 'Nearest care', href: landingRoutes.hospitals },
          { label: 'Coming in FYP-II', href: landingRoutes.fyp2 },
        ],
      },
      {
        title: 'Account',
        links: [
          { label: 'Sign up', href: landingRoutes.register },
          { label: 'Log in', href: landingRoutes.login },
        ],
      },
    ],
    project: 'FAST-NU Karachi · FYP-I, 2026–27',
    credit:
      'Landing design adapted from “Cairn Agents Landing” by Kedhareswer Naidu (MIT licence).',
    word: 'OSCC',
  },
} as const;
