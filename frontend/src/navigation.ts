import { strings } from './strings';

export const paths = {
  home: '/',
  login: '/login',
  register: '/register',
  forgotPassword: '/forgot-password',
  resetPassword: '/reset-password',
  verifyEmail: '/verify-email',
  screening: '/screening',
  research: '/research',
  compare: '/compare',
  hospitals: '/hospitals',
  support: '/support',
  contact: '/contact',
  privacy: '/privacy',
  terms: '/terms',
  recommendations: '/care/recommendations',
  treatment: '/treatment',
  admin: '/admin',
  fyp2: '/fyp2',
  fyp2Appointments: '/fyp2/appointments',
  fyp2Prescriptions: '/fyp2/prescriptions',
  fyp2Reminders: '/fyp2/reminders',
  upload: '/upload',
} as const;

export interface NavItem {
  path: string;
  label: string;
  group: 'patient' | 'admin';
}

export const navItems: readonly NavItem[] = [
  { path: paths.home, label: 'Home', group: 'patient' },
  { path: paths.screening, label: 'Image Screening', group: 'patient' },
  { path: paths.hospitals, label: 'Find Care', group: 'patient' },
  { path: paths.research, label: 'Research & Insights', group: 'patient' },
  { path: paths.fyp2, label: 'My Care', group: 'patient' },
  { path: paths.contact, label: 'Contact Us', group: 'patient' },
];

export const flowSteps: readonly {
  key: string;
  label: string;
  match: (path: string) => boolean;
}[] = [
  { key: 'screening', label: strings.nav.screening, match: (p) => p === paths.screening },
  { key: 'hospitals', label: strings.nav.hospitals, match: (p) => p === paths.hospitals },
];

export function isFlowPath(path: string): boolean {
  return flowSteps.some((step) => step.match(path));
}
