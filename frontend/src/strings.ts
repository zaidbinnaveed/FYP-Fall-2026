/**
 * User-facing strings, kept in one place so they can be edited (or localized to Urdu) later.
 *
 * Medical wording rules (CLAUDE.md section 3, SRS Appendix B):
 * - `outcomeText` is copied VERBATIM from SRS Appendix B. Do not reword it.
 * - The non-diagnostic disclaimer appears on every result and on the chatbot screen (NFR-SAF-01).
 * - No text here may give a diagnosis, a dose, or advice to stop or change medication.
 */
import type { Outcome } from './domain/outcome';

export const strings = {
  appName: 'OSCC Health Intelligence',
  skipToContent: 'Skip to main content',
  demoBanner: 'Demo mode — sample data, not a medical device',
  primaryNavLabel: 'Main',
  flowLabel: 'Screening steps',
  footer:
    'Research prototype (FAST-NU Karachi final year project). Not a medical device. Every number in this demo is sample data unless it says "Results from run folders".',

  // Navigation and flow steps
  nav: {
    screening: 'Screening',
    research: 'Research results',
    fyp2: 'FYP-II preview',
    home: 'Home',
    upload: 'Upload',
    result: 'Result',
    hospitals: 'Find care',
    support: 'Support',
    compare: 'Compare models',
    treatment: 'Treatment & reminders',
    admin: 'Admin benchmark',
    login: 'Log in',
    register: 'Register',
  },
  signedInAs: (name: string) => `Signed in as ${name} (demo)`,
  logOut: 'Log out',

  // Disclaimer (NFR-SAF-01). Based on the SRS constraint "a research prototype and screening aid;
  // it is not a medical device and must not be used for clinical decisions".
  disclaimerHeading: 'Important',
  disclaimer:
    'This is a research prototype and screening aid. It is not a medical device and does not give a diagnosis. Do not use it to make clinical decisions; always consult a qualified doctor.',

  // Data sources (report JSON vs fixtures)
  sourceReport: 'Results from run folders',
  sourceSample: 'Sample data — not real results',
  reportGeneratedAt: (when: string) => `Report generated ${when} (PKT)`,
  loading: 'Loading…',

  // Home
  homeHeading: 'OSCC Health Intelligence',
  homeIntro:
    'This demo shows the planned screens of the system: screening of H&E oral histopathology images, comparison of models, nearest hospitals, treatment reminders and an administrator benchmark.',
  homeDemoNote:
    'No real model runs here. Results come from fixed sample cases so the screens can be reviewed before the real system is connected.',
  homeStart: 'Start the demo (log in)',
  homeSkipLogin: 'Go straight to upload',

  // Login / Register (UC-USR-01, UC-USR-02) — mock
  loginHeading: 'Log in',
  registerHeading: 'Register',
  authDemoNote:
    'Demo only: any input is accepted, nothing is sent anywhere and no password is stored.',
  emailLabel: 'Email',
  passwordLabel: 'Password',
  nameLabel: 'Full name',
  loginSubmit: 'Log in',
  registerSubmit: 'Create demo account',
  noAccount: 'No account yet?',
  haveAccount: 'Already registered?',
  demoUserName: 'Demo user',

  // Upload (UC-SCR-01)
  uploadHeading: 'Upload an H&E image',
  uploadIntro:
    'Choose an image file or one of the sample cases. In this demo the file never leaves your browser and no model is run.',
  uploadFileLabel: 'Histopathology image (JPEG, PNG or TIFF, up to 20 MB)',
  uploadSubmit: 'Screen this image (demo)',
  uploadNoFile: 'Choose a file first.',
  uploadBadType: 'This file type is not supported. Choose a JPEG, PNG or TIFF image.',
  uploadTooLarge: 'This file is larger than 20 MB. Choose a smaller image.',
  uploadFileRule:
    'Demo rule: the sample case is picked from the file name, so the same file name always gives the same sample result.',
  samplesHeading: 'Or choose a sample case',
  sampleChoose: (title: string) => `Use ${title}`,

  // Result (UC-SCR-02)
  resultHeading: 'Screening result',
  resultNotFound: 'This sample case does not exist.',
  resultFromSample: (title: string) =>
    `Demo: this is the fixed result of ${title}. No model was run on any image.`,
  resultFromFile: (fileName: string, title: string) =>
    `Demo: the file "${fileName}" was not analysed. ${title} was chosen from its file name.`,
  probabilityLabel: 'OSCC probability (p)',
  thresholdLabel: 'Threshold (τ)',
  marginLabel: 'Inconclusive margin (m)',
  modelVersionLabel: 'Model version',
  outcomeRuleLabel: 'Rule applied',
  explanationHeading: 'Explanation map',
  explanationPlaceholder:
    'Placeholder. When a real model is connected, a heat map (Grad-CAM for CNNs, attention rollout for ViT) will show which regions influenced the result.',
  findHospitalsPrompt: 'Find nearest hospitals',
  hospitalsLink: 'Hospital search',
  supportLink: 'Support',
  compareLink: 'Compare models for this case',
  newScreening: 'Screen another image',

  // Outcomes. `outcomeLabel` is a short label shown with the icon; `outcomeText` is SRS Appendix B verbatim.
  outcomeLabel: {
    oscc_suspected: 'OSCC suspected',
    inconclusive: 'Inconclusive',
    non_oscc: 'No OSCC features detected',
  } satisfies Record<Outcome, string>,
  outcomeText: {
    oscc_suspected: 'Features suggestive of OSCC detected — medical review recommended.',
    inconclusive: 'Inconclusive — medical review recommended.',
    non_oscc:
      'No OSCC features detected by the model — this is not a diagnosis; consult a doctor if symptoms persist.',
  } satisfies Record<Outcome, string>,
  outcomeRule: {
    oscc_suspected: 'p ≥ τ + m',
    inconclusive: 'τ − m ≤ p < τ + m',
    non_oscc: 'p < τ − m',
  } satisfies Record<Outcome, string>,

  // Compare (UC-SCR-03)
  compareHeading: 'Compare models',
  researchHeading: 'Research results',
  researchIntro:
    'Test-set results of the four image models (CNN and Vision Transformer) and three tabular models, each with a 95% confidence interval. Numbers come from the saved run folders when the report is synced.',
  compareIntro:
    'CNN, Vision Transformer and tabular models side by side. Predictions for a sample case are always sample data; benchmark metrics come from the research report when it is available.',
  compareCaseLabel: 'Sample case',
  comparePredictionsHeading: 'Predictions for this sample case',
  compareMetricsHeading: 'Benchmark metrics (test set)',
  colModel: 'Model',
  colFamily: 'Family',
  colProbability: 'Probability (p)',
  colThreshold: 'τ',
  colOutcome: 'Outcome',
  colStatus: 'Status',
  colAuc: 'AUC (95% CI)',
  colRecall: 'Recall (95% CI)',
  colSpecificity: 'Specificity (95% CI)',
  colF1: 'F1 (95% CI)',
  colParams: 'Parameters',
  colLatency: 'CPU latency (ms)',
  colActive: 'Active',
  notYetRun: 'not yet run',
  notApplicable: 'n/a',
  tabularNote:
    'Tabular models use a different input (a table of features, not an image), so they have no prediction for an image case.',

  // Hospitals (UC-HOS-01..03) — fictional
  hospitalsHeading: 'Nearest hospitals',
  hospitalsDemoNote:
    'Demo: all hospitals, addresses and distances below are fictional. No location is read from your device.',
  hospitalsLocation: 'Location used: demo location (fictional)',
  facilityFilterLegend: 'Facility type',
  facilityType: {
    oncology_center: 'Oncology centre',
    ent_clinic: 'ENT clinic',
    general_hospital_oncology_ward: 'General hospital (oncology ward)',
  },
  distanceLabel: (km: string) => `${km} km (straight-line distance)`,
  straightLineNote:
    'Distances are straight-line distances, not road distances. A road route is not available in the demo.',
  hospitalDetails: 'Details',
  hospitalAddress: 'Address',
  hospitalPhone: 'Phone',
  phoneNotInDemo: 'Not shown in the demo',
  noHospitals: 'No hospitals match the selected facility types.',
  continueToSupport: 'Continue to support',

  // Treatment plan and reminders (UC-MED-01..03)
  treatmentHeading: 'Treatment plan and medication reminders',
  treatmentNote:
    'Reminders only repeat what you entered from your prescription. This app never suggests a dose and never advises starting, stopping or changing a medicine — ask your doctor or pharmacist.',
  planHeading: 'Your plan (as entered)',
  medicineLabel: 'Medicine name',
  doseLabel: 'Dose as written on your prescription',
  timeLabel: 'Reminder time',
  addEntry: 'Add to plan',
  entryMissing: 'Enter the medicine name, the dose from your prescription and a time.',
  enteredByUser: 'entered by the user',
  remindersHeading: 'Today’s reminders',
  reminderStatus: {
    scheduled: 'Scheduled',
    taken: 'Taken',
    skipped: 'Skipped',
    snoozed: 'Snoozed',
    missed: 'Missed',
  },
  markTaken: 'Mark as taken',
  snooze: 'Snooze 10 min',
  skip: 'Skip',
  adherenceHeading: 'Adherence (last 7 days)',
  adherenceSummary: (taken: number, total: number) =>
    `${taken} of ${total} reminders marked as taken`,
  colMedicine: 'Medicine',
  colDose: 'Dose (as entered)',
  colTimes: 'Times',
  colTime: 'Time',
  colAction: 'Action',

  // Admin (UC-ADM-03)
  adminHeading: 'Admin benchmark and model registry',
  adminNote:
    'Demo: in the real system only administrators see this page. Registry statuses here are sample data.',
  registryHeading: 'Model registry',
  activeYes: 'Active',
  activeNo: '—',
  notActive: 'Not active',
  registryStatus: {
    registered: 'Registered',
    validated: 'Validated',
    active: 'Active',
    retired: 'Retired',
  },
  dummyModelNote:
    'dummy-v0 is the demo model the screens are built against; it has no real weights and no metrics.',
  reportNotes: 'Report notes',

  // Support / chatbot placeholder (UC-CHT-01)
  supportHeading: 'Support',
  chatbotHeading: 'Patient-support assistant',
  chatbotBody:
    'The assistant lives behind the button in the bottom-right corner of every page. It guides you through the site and explains results in plain language.',
  chatbotHelp:
    'If you are worried about a symptom or a result, please speak to a doctor or visit a hospital.',
  treatmentLink: 'Treatment plan and reminders',

  // Shell, menus and shared states (UI refinement, Dec 2026)
  bannerDetail: 'Numbers marked “Results from run folders” come from the real research report.',
  menuOpen: 'Open menu',
  menuClose: 'Close menu',
  navPatientGroup: 'Patient',
  navAdminGroup: 'Administrator',
  accountLabel: 'Account',
  retry: 'Try again',
  loadError: 'This data could not be loaded.',
  dismiss: 'Dismiss',
  tableRegion: (name: string) => `${name}, scrollable table`,
  notificationsLabel: 'Notifications',

  // Home feature cards
  homeFeatures: [
    {
      title: 'Screening',
      text: 'Upload an H&E image and see how a result is shown, with the outcome rule and disclaimer.',
    },
    {
      title: 'Model comparison',
      text: 'CNN, Vision Transformer and tabular models side by side, with 95% confidence intervals.',
    },
    {
      title: 'Hospitals and reminders',
      text: 'Nearest-hospital list (fictional in the demo) and reminders that repeat your prescription.',
    },
  ],

  // Upload drop zone
  dropTitle: 'Drag and drop an H&E image here',
  dropOr: 'or',
  browseFiles: 'Browse files',
  dropHint: 'JPEG, PNG or TIFF · up to 20 MB',
  selectedFile: 'Selected file',
  removeFile: 'Remove file',
  fileSize: (bytes: number) =>
    bytes >= 1024 * 1024
      ? `${(bytes / (1024 * 1024)).toFixed(1)} MB`
      : `${Math.max(1, Math.round(bytes / 1024))} KB`,

  // Result card
  bandHeading: 'Where p falls on the 0–1 scale',
  bandZone: { low: 'below τ − m', mid: 'τ − m to τ + m', high: 'τ + m and above' },
  bandSummary: (p: string, tau: string, m: string) =>
    `Probability ${p} on a scale from 0 to 1. Threshold ${tau}, margin ${m}.`,
  explanationCaption: 'Grad-CAM (CNNs) or attention rollout (ViT) — not available in the demo',
  nextStepsHeading: 'Next steps',

  // Compare
  chartHeading: 'AUC-ROC with 95% CI (test set)',
  chartAxisNote: (lo: string) =>
    `The axis starts at ${lo} so the differences are visible; whiskers show the 95% CI.`,
  groupImage: 'Image models (CNN and ViT)',
  groupTabular: 'Tabular models (feature table)',
  latencyUnit: { image: 'per 224 px patch', tabular: 'per feature row' },

  // Admin dashboard
  kpiBestAuc: 'Best test AUC-ROC',
  kpiModels: 'Models with results',
  kpiModelsValue: (n: number, total: number) => `${n} of ${total}`,
  kpiDataset: 'Dataset (kept images)',
  kpiDatasetSplit: (train: number, val: number, test: number) =>
    `train ${train.toLocaleString('en-GB')} · val ${val.toLocaleString('en-GB')} · test ${test.toLocaleString('en-GB')}`,
  kpiDatasetMissing: 'Not synced (run sync-report with --dataset)',
  kpiReport: 'Report generated',
  kpiNoReport: 'No report synced',
  sourcesHeading: 'Where these numbers come from',
  sourceMetricsLabel: 'Benchmark metrics, τ, parameters, latency',
  sourceRegistryLabel: 'Registry status and active model',
  registrySampleChip: 'Sample data — no registry backend in the demo',
  runFolderLabel: 'Run folder',
  versionLabel: 'Version',

  // Hospitals
  directions: 'Directions',
  directionsToast: (name: string) =>
    `Directions are not available in the demo: ${name} is fictional.`,

  // Treatment
  toastAdded: (name: string) => `Added “${name}” to your plan.`,
  toastStatus: (status: string, name: string, time: string) => `${name} at ${time}: ${status}.`,
  adherencePercent: (pct: number) => `${pct}% taken`,

  // Support
  chatbotStatus:
    'Guarded: it never gives a diagnosis, a dose or advice to change medication, and images are never sent to it. Added for FYP-I by the team on 1 Dec 2026 (errata E18), pending the supervisor’s confirmation.',
  openAssistant: 'Open the assistant',
  supportNowHeading: 'What you can do now',
  supportHospitalsText: 'See the nearest hospitals (fictional in the demo).',
  supportTreatmentText: 'Keep track of the medicines on your prescription.',

  auth: {
    loginLead: 'Welcome back. Log in to keep your screenings and reminders together.',
    registerLead: 'Create an account with your email and a password you have not used elsewhere.',
    confirmPasswordLabel: 'Confirm password',
    showPassword: 'Show password',
    hidePassword: 'Hide password',
    passwordRule: 'At least 10 characters, with letters and numbers.',
    passwordsDiffer: 'The two passwords do not match.',
    passwordWeak: 'Use at least 10 characters with letters and numbers.',
    nameRequired: 'Enter your name.',
    emailInvalid: 'Enter a valid email address.',
    strengthLabel: 'Password strength',
    strength: ['Too short', 'Weak', 'Fair', 'Good', 'Strong'] as const,
    forgotLink: 'Forgot password?',
    forgotHeading: 'Reset your password',
    forgotLead: 'Enter your account email and we will create a reset link.',
    forgotSubmit: 'Create reset link',
    forgotDone:
      'If an account exists for that email, a reset link has been created. In this demo the link is printed in the API server console; sending it by email comes in FYP-II.',
    resetHeading: 'Choose a new password',
    resetSubmit: 'Save new password',
    resetDone: 'Your password has been changed. You can now log in.',
    resetMissingToken: 'This reset link is incomplete. Request a new one.',
    verifyHeading: 'Verify your email',
    verifyWorking: 'Checking your link…',
    verifyDone: 'Your email is verified. You can now log in.',
    registeredHeading: 'Check your verification link',
    registered:
      'Your account has been created. In this demo the verification link is printed in the API server console; sending it by email comes in FYP-II. Open the link, then log in.',
    resend: 'Create a new verification link',
    resendDone: 'A new verification link has been created in the API server console.',
    or: 'or',
    googleNotConfigured: 'Google sign-in is not configured on this server.',
    googleLoading: 'Loading Google sign-in…',
    emailFyp2: 'Email delivery: FYP-II',
    errors: {
      INVALID_CREDENTIALS: 'The email or password is not correct.',
      ACCOUNT_LOCKED: 'Too many failed attempts. The account is locked until',
      ACCOUNT_PENDING_VERIFICATION: 'Verify your email before logging in.',
      ACCOUNT_PENDING_APPROVAL: 'This account is waiting for administrator approval.',
      ACCOUNT_DEACTIVATED: 'This account has been deactivated.',
      EMAIL_EXISTS: 'An account with this email already exists. Try logging in.',
      TOKEN_INVALID: 'This link is invalid or has expired. Request a new one.',
      GOOGLE_NOT_CONFIGURED: 'Google sign-in is not configured on this server.',
      GOOGLE_TOKEN_INVALID: 'Google sign-in did not succeed. Please try again.',
      NETWORK_ERROR: 'The server could not be reached. Is the API running?',
      fallback: 'Something went wrong. Please try again.',
    } as Record<string, string>,
  },

  assistant: {
    open: 'Ask the assistant',
    close: 'Close assistant',
    title: 'OSCC assistant',
    subtitle: 'Guides you through the site and explains results in plain language.',
    inputLabel: 'Your message',
    placeholder: 'Ask about the site, the models or your result…',
    send: 'Send',
    thinking: 'Thinking…',
    intro:
      'Hello. I can show you around this research prototype, explain how the models were tested, and explain a screening result in plain language. I never give a diagnosis or medical advice.',
    quick: ['What can I do on this site?', 'How good are the models?', 'What are the limitations?'],
    explainResult: 'Explain my screening result',
    explainPrompt:
      'Please explain my screening result in plain language: what the outcome band means, what τ and the margin mean, how well this model did on the test set, and the limitations.',
    rateLimited: (s: number) =>
      `You are sending messages quickly. Please wait ${s} s and try again.`,
    failed: 'The assistant could not answer just now. Please try again.',
    imagesNever: 'Images are never sent to the assistant.',
    helplines: 'Support you can contact',
  },

  location: {
    heading: 'Find care near you',
    lead: 'Share your approximate location to open oncology hospitals near you in Google Maps.',
    consentHeading: 'Your location',
    consentText:
      'Your browser will ask for permission. Only coordinates rounded to 2 decimal places (about 1 km) are used, and they are not sent to our server — they go to Google Maps only when you open the link.',
    useLocation: 'Use my location',
    locating: 'Getting your location…',
    coords: (lat: string, lng: string) => `Approximate location: ${lat}, ${lng}`,
    openMaps: 'Open nearby cancer hospitals in Google Maps',
    opensNewTab: '(opens in a new tab)',
    cityLabel: 'Or search near a city or area',
    cityPlaceholder: 'e.g. Karachi',
    citySubmit: 'Search in Google Maps',
    denied: 'Location permission was denied. You can search by city instead.',
    unavailable: 'Your location is not available right now. You can search by city instead.',
    timeout: 'Getting your location took too long. Try again or search by city.',
    unsupported: 'This browser cannot share a location. You can search by city instead.',
    fyp2Heading: 'Nearest-hospital ranking via the Google Maps Places API',
    fyp2Text:
      'Ranking hospitals by distance and facility type inside this app needs the Places API and a verified hospital list. It arrives in FYP-II.',
    disclaimer:
      'Hospital information comes from Google Maps, not from this project. Call ahead to confirm services and opening hours.',
  },

  fyp2: 'Coming in FYP-II',

  screening: {
    heading: 'Screen an H&E image',
    lead: 'Upload an oral histopathology image. Our trained model checks that it looks like an H&E slide, scores it patch by patch and shows where it looked.',
    loginNeeded: 'Log in or create an account to run the model. Screenings belong to your account.',
    modelHeading: 'Model',
    modelDefault: 'Selected by the project rule (highest test AUC)',
    modelFast: 'Faster on a laptop CPU',
    testAuc: 'Test AUC-ROC',
    cpuPerPatch: (ms: string) => `${ms} ms per 224 px patch on the evaluation CPU`,
    modelsUnavailable: 'The model list could not be loaded. Is the inference service running?',
    submit: 'Run the model',
    another: 'Screen another image',
    steps: [
      'Uploaded',
      'Checking the H&E colour profile',
      'Scoring image patches',
      'Building the explanation map',
    ],
    working: 'The model is working. A ViT on a laptop CPU can take about half a minute.',
    resultHeading: 'Result',
    modelUsed: 'Model',
    inferenceTime: 'Inference time',
    seconds: (ms: number) => `${(ms / 1000).toFixed(1)} s`,
    patches: 'Patches scored',
    heCheck: 'H&E colour check',
    hePassed: 'Passed',
    explanationHeading: 'Explanation map',
    explanationGradcam: 'Grad-CAM: warmer areas influenced the score more.',
    explanationRollout: 'Attention rollout: warmer areas received more attention.',
    explanationMissing: 'No explanation map was produced for this image.',
    original: 'Your image',
    testPerformance: (auc: string) => `On the held-out test set this model reached AUC-ROC ${auc}.`,
    explain: 'Explain this result',
    findCare: 'Find care near you',
    errors: {
      NOT_HE_IMAGE:
        'This does not appear to be an H&E-stained histopathology image, so it was not scored. Upload a pink-and-purple H&E slide image.',
      UNSUPPORTED_FILE_TYPE: 'Choose a JPEG, PNG or TIFF image.',
      FILE_TOO_LARGE: 'The image is larger than 20 MB.',
      SERVICE_UNAVAILABLE:
        'The model service is not running. Start the inference service and try again.',
      INFERENCE_TIMEOUT: 'The model took too long. Try EfficientNet-B0, which is faster on a CPU.',
      UNAUTHENTICATED: 'Your session has ended. Log in again.',
      fallback: 'The screening could not be completed. Please try again.',
    } as Record<string, string>,
  },

  // Not found
  notFoundHeading: 'Page not found',
  notFoundBody: 'The page you asked for does not exist.',
  backHome: 'Go to the home page',
} as const;
