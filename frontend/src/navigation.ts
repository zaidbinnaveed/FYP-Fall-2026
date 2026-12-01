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
  { path: paths.screening, label: strings.nav.screening, group: 'patient' },
  { path: paths.research, label: strings.nav.research, group: 'patient' },
  { path: paths.hospitals, label: strings.nav.hospitals, group: 'patient' },
  { path: paths.treatment, label: strings.nav.treatment, group: 'patient' },
  { path: paths.fyp2, label: strings.nav.fyp2, group: 'patient' },
  { path: paths.admin, label: strings.nav.admin, group: 'admin' },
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
