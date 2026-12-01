import { Hourglass } from 'lucide-react';
import { fyp2Copy } from './copy';

export function Fyp2Badge({ id }: { id?: string }) {
  return (
    <span className="fyp2-badge" data-testid="fyp2-badge" id={id}>
      <Hourglass aria-hidden="true" size={14} />
      <span>{fyp2Copy.badge}</span>
    </span>
  );
}

export function Fyp2Banner() {
  return (
    <div className="fyp2-banner" role="note">
      <Fyp2Badge />
      <p>{fyp2Copy.badgeDetail}</p>
    </div>
  );
}
