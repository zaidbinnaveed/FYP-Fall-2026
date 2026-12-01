import { Info } from 'lucide-react';
import { strings } from '../strings';

export function Disclaimer() {
  return (
    <div className="notice" role="note" data-testid="disclaimer">
      <Info aria-hidden="true" className="notice-icon" size={20} />
      <p>
        <strong>{strings.disclaimerHeading}:</strong> {strings.disclaimer}
      </p>
    </div>
  );
}
