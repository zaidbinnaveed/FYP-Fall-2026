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
    login: { label: 'Log in', href: landingRoutes.login },
  },
  hero: {
    titleLines: ['A closer look at', 'oral cancer screening.'],
    subtitle:
      'Explore research-based screening of stained oral tissue images, ask Aster about the results, and find care nearby.',
    primary: { label: 'Start Image Screening', href: landingRoutes.screening },
    secondary: { label: 'Explore Research', href: '/research' },
    artLabel: 'Drawn illustration of a stained tissue slide (not patient data)',
    artCaption: 'Illustration only — drawn art, not patient data',
    artSteps: ['Upload', 'Screening', 'Explanation', 'Nearest care'],
  },
  how: {
    kicker: 'How it works',
    title: 'From image to result',
    text: 'Use a laboratory tissue image, then review the model output and its limitations.',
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
      'Because the choice is made on the test set, its test score is an optimistic estimate. Repeating the comparison across training seeds would help assess stability.',
    sampleNote:
      'These are sample numbers for reviewing the layout only. Real results appear here once the research report is synced.',
    tabularSuffix: ' (tabular)',
  },
  features: {
    kicker: 'Features',
    title: 'Explore our services',
    nowHeading: 'Platform services',
    nextHeading: 'Coming Soon',
  },
  safety: {
    kicker: 'Safety & privacy',
    title: 'Screening safety and privacy',
    disclaimerHeading: 'Not a diagnosis',
    points: [
      {
        title: 'Your images stay with our model',
        text: 'Images are processed by our own screening model and are never sent to the chat assistant.',
      },
      {
        title: 'Location kept coarse',
        text: 'Only coordinates rounded to 2 decimal places are used for the Maps link — roughly a neighbourhood, not an address.',
      },
      {
        title: 'No clinical claims',
        text: 'Results describe model performance on a research dataset. Metrics on this page are read from the research report, or clearly marked as sample data.',
      },
    ],
  },
  cta: {
    kicker: 'Try it',
    titleLines: ['See how the screening', 'works for yourself.'],
    text: 'Use an eligible tissue image to explore the screening workflow.',
    primary: { label: 'Start Image Screening', href: landingRoutes.screening },
    secondary: { label: 'Sign up', href: landingRoutes.register },
  },
} as const;
