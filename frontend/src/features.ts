import { paths } from './navigation';

export interface LiveServices {
  screening_ready: boolean;
  assistant_configured: boolean;
}

export const platformServices = [
  {
    id: 'screening',
    label: 'Image Screening',
    path: paths.screening,
    description: 'Analyze an H&E tissue image and review the research model output.',
    requiresAccount: true,
    dependency: 'screening_ready',
  },
  {
    id: 'research',
    label: 'Research & Insights',
    path: paths.research,
    description: 'Explore model performance, confidence intervals, and study limitations.',
    requiresAccount: false,
    dependency: null,
  },
  {
    id: 'find-care',
    label: 'Find Care',
    path: paths.hospitals,
    description:
      'Search for healthcare facilities in Google Maps using your city or approximate location.',
    requiresAccount: false,
    dependency: null,
  },
  {
    id: 'aster',
    label: 'Meet Aster',
    path: null,
    description: 'Ask about oral cancer, research, and how to use the platform.',
    requiresAccount: false,
    dependency: 'assistant_configured',
  },
] as const;

export function availabilityMessage(
  feature: (typeof platformServices)[number],
  services: LiveServices | undefined,
): string | undefined {
  if (!feature.dependency) return undefined;
  if (!services) return 'Service availability could not be confirmed.';
  if (!services[feature.dependency]) return 'Temporarily unavailable';
  if (feature.id === 'screening') return 'Screening service online. Sign in to upload.';
  return 'AI service configured';
}

export const comingSoon = 'Coming Soon';

export const upcoming = [
  {
    id: 'treatment',
    path: paths.treatment,
    label: 'Treatment management',
    description: 'Organize the care plan you agree on with your healthcare team.',
    capabilities: ['Review planned care milestones', 'Keep related care tasks in one place'],
  },
  {
    id: 'appointments',
    path: paths.fyp2Appointments,
    label: 'Appointment scheduling',
    description: 'Keep track of visits with healthcare facilities.',
    capabilities: ['Request a visit where supported', 'Review upcoming appointments'],
  },
  {
    id: 'prescriptions',
    path: paths.fyp2Prescriptions,
    label: 'Prescription management',
    description: 'Review information extracted from a prescription before saving it.',
    capabilities: ['Review extracted prescription details', 'Correct the details before saving'],
  },
  {
    id: 'reminders',
    path: paths.fyp2Reminders,
    label: 'Medication reminders',
    description: 'Set up reminders for a schedule agreed with your healthcare professional.',
    capabilities: ['Choose reminder times', 'Receive email reminders'],
  },
  {
    id: 'recommendations',
    path: paths.recommendations,
    label: 'Advanced hospital recommendations',
    description: 'Explore oncology and ENT facilities by location and specialty.',
    capabilities: ['Search for relevant specialties', 'Compare results by distance'],
  },
] as const;
