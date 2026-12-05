import { paths } from '../navigation';

const destinations = [
  { path: paths.home, label: 'Home', aliases: ['home', 'home page', 'landing page'] },
  {
    path: paths.screening,
    label: 'Screening model',
    aliases: ['screening', 'model', 'model page', 'screening model', 'upload page'],
  },
  {
    path: paths.research,
    label: 'Research results',
    aliases: ['research', 'research results', 'benchmark', 'model comparison'],
  },
  {
    path: paths.hospitals,
    label: 'Find care',
    aliases: ['care', 'find care', 'hospitals', 'hospital finder'],
  },
  {
    path: paths.treatment,
    label: 'Treatment and reminders',
    aliases: ['treatment', 'reminders', 'treatment and reminders'],
  },
  { path: paths.support, label: 'Support', aliases: ['support'] },
  { path: paths.login, label: 'Log in', aliases: ['log in', 'login', 'sign in'] },
  {
    path: paths.register,
    label: 'Register',
    aliases: ['register', 'sign up', 'create an account'],
  },
  {
    path: paths.fyp2,
    label: 'FYP-II preview',
    aliases: ['fyp-ii', 'fyp ii', 'fyp 2', 'fyp-ii preview'],
  },
  {
    path: paths.fyp2Appointments,
    label: 'Appointments preview',
    aliases: ['appointments', 'appointments preview'],
  },
  {
    path: paths.fyp2Prescriptions,
    label: 'Prescriptions preview',
    aliases: ['prescriptions', 'prescriptions preview'],
  },
  {
    path: paths.fyp2Reminders,
    label: 'Reminder calendar preview',
    aliases: ['reminder calendar', 'calendar', 'reminder calendar preview'],
  },
  { path: paths.admin, label: 'Admin benchmark', aliases: ['admin', 'admin benchmark'] },
];

export function isSiteDestination(path: string): boolean {
  return destinations.some((destination) => destination.path === path);
}

export function requestedDestination(text: string) {
  const request = text
    .toLowerCase()
    .trim()
    .replace(/[.!?]+$/, '')
    .replace(/\s+/g, ' ');
  const match =
    /^(?:can you |could you )?(?:please )?(?:open |go to |take me to |navigate to |show me )(?:the )?(.+?)(?: please)?$/.exec(
      request,
    );
  if (!match?.[1]) return undefined;
  const target = match[1];
  return destinations.find(
    (destination) => destination.path === target || destination.aliases.includes(target),
  );
}
