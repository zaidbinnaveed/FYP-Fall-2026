export const fyp2Copy = {
  appName: 'OSCC Health Intelligence',
  badge: 'Coming in FYP-II',
  badgeDetail: 'Preview only. This part is planned for FYP-II and does not work yet.',
  sampleLayout: 'Sample layout — no real availability',
  samplePlan: 'Sample data — example plan, not a real prescription',

  hub: {
    heading: 'Coming in FYP-II',
    lead: 'Previews of features planned for the second half of the project. They show the intended layout only; none of them sends, saves or books anything.',
    open: 'Open preview',
    items: {
      appointments: {
        title: 'Appointments',
        description:
          'A booking layout for the fictional demo facilities. Every control is switched off: booking with real facilities arrives in FYP-II.',
      },
      prescriptions: {
        title: 'Prescriptions',
        description:
          'Choose a prescription PDF or take a photo with your camera and see it on screen. Everything stays in your browser. Reading the medicines from it arrives in FYP-II.',
      },
      reminders: {
        title: 'Reminders calendar',
        description:
          'A month and week calendar showing how daily reminders will look, using the example plan. Email reminders arrive in FYP-II.',
      },
    },
  },

  appointments: {
    heading: 'Appointments',
    lead: 'How booking a visit will look. Choose a facility, a date and a time slot.',
    disabledNote:
      'Booking is switched off in this preview. Real booking with facilities arrives in FYP-II; nothing on this page is sent or saved.',
    fictionalNote:
      'The facilities listed are fictional demo entries (Demo Hospital A–E), not real hospitals.',
    stepFacility: 'Facility',
    facilityLabel: 'Choose a facility',
    facilityPlaceholder: 'Select a demo facility',
    stepDate: 'Date',
    dateLabel: 'Choose a date',
    stepSlot: 'Time slot',
    slotsLegend: 'Choose a time slot',
    slotsNote: 'Example slot times to show the layout. They are not real availability.',
    morning: 'Morning',
    afternoon: 'Afternoon',
    summaryHeading: 'Your booking',
    summaryEmpty: 'No booking can be made in this preview.',
    book: 'Book appointment',
  },

  prescriptions: {
    heading: 'Prescriptions',
    lead: 'Add a prescription as a PDF or take a photo of it, and check it on screen.',
    localOnly:
      'Nothing is uploaded. The file or photo stays in this browser tab and is gone when you leave the page.',
    pdfHeading: 'Upload a PDF',
    pdfChoose: 'Choose a PDF',
    pdfHint: 'PDF only, up to 10 MB.',
    pdfOr: 'or drop it here',
    pdfWrongType: 'This file is not a PDF. Please choose a PDF file.',
    pdfTooLarge: 'This PDF is larger than 10 MB. Please choose a smaller file.',
    pdfReady: 'PDF ready to preview.',
    pdfPreviewTitle: (name: string) => `Preview of ${name}`,
    pdfRemove: 'Remove PDF',
    pdfFallback: 'If the preview stays blank, your browser cannot show PDFs inside the page.',
    pdfOpen: 'Open the PDF in a new tab',
    cameraHeading: 'Scan with camera',
    cameraIntro:
      'Your browser asks for camera permission only when you press the button. The photo is not saved or sent.',
    cameraStart: 'Start camera',
    cameraStarting: 'Starting camera…',
    cameraLive: 'Camera preview',
    cameraCapture: 'Take photo',
    cameraStop: 'Stop camera',
    cameraRetake: 'Take another photo',
    cameraClear: 'Discard photo',
    cameraCaptured: 'Photo of the prescription',
    cameraCapturedNote: 'Photo taken. The camera has been turned off.',
    cameraDenied:
      'Camera permission was refused. To scan, allow camera access for this site in your browser settings and try again. You can still upload a PDF.',
    cameraNotFound: 'No camera was found on this device. You can still upload a PDF.',
    cameraInUse:
      'The camera is being used by another app. Close that app and try again, or upload a PDF.',
    cameraInsecure:
      'The camera only works on a secure (https) page. Open the site over https, or upload a PDF.',
    cameraUnsupported: 'This browser does not support the camera. You can still upload a PDF.',
    cameraFailed: 'The camera could not be started. Please try again, or upload a PDF.',
    extract: 'Extract medicines & schedule',
    extractNote:
      'Reading medicines and times from a prescription arrives in FYP-II. Until then, add your plan by hand on the Treatment page.',
    treatmentLink: 'Go to the Treatment page',
  },

  reminders: {
    heading: 'Reminders calendar',
    lead: 'How your daily reminders will look across a month or a week.',
    planNote:
      'The calendar repeats the example plan every day. It only shows the times entered; it never suggests what or how much to take.',
    viewLabel: 'Calendar view',
    month: 'Month',
    week: 'Week',
    previous: (unit: string) => `Previous ${unit}`,
    next: (unit: string) => `Next ${unit}`,
    today: 'Today',
    legendHeading: 'Legend',
    todayLegend: 'Today',
    remindersCount: (n: number) => `${n} reminder${n === 1 ? '' : 's'}`,
    emailHeading: 'Email reminders',
    emailNote:
      'Reminder emails at the times in your plan arrive in FYP-II. No email is sent from this preview.',
    browserHeading: 'Reminders that work today',
    browserNote:
      'The browser reminders on the Treatment page already work in this demo: mark doses as taken, skipped or snoozed there.',
    treatmentLink: 'Open the Treatment page',
  },
} as const;
