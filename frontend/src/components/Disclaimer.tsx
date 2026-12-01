import { Info } from 'lucide-react';
import { strings } from '../strings';

/** Non-diagnostic disclaimer (NFR-SAF-01): on every result and on the chatbot screen. */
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
