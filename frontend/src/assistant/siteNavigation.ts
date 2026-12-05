import { upcoming } from '../features';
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
  { path: paths.contact, label: 'Contact Us', aliases: ['support', 'contact', 'contact us'] },
  { path: paths.fyp2, label: 'My Care', aliases: ['my care', 'upcoming features'] },
  ...upcoming.map((feature) => ({
    ...feature,
    aliases: [
      feature.label.toLowerCase(),
      ...({
        '/treatment': ['treatment'],
        '/fyp2/reminders': ['reminders', 'calendar'],
        '/fyp2/appointments': ['appointments'],
        '/fyp2/prescriptions': ['prescriptions'],
      }[feature.path as string] ?? []),
    ],
    comingSoon: true,
  })),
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
  if (
    /^(?:help me )?find (?:a )?(?:nearby )?(?:healthcare facilit(?:y|ies)|hospitals?)$/.test(
      request,
    )
  ) {
    return destinations.find((destination) => destination.path === paths.hospitals);
  }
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
