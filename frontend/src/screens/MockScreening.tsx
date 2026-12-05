import { useState } from 'react';
import { Link } from 'react-router';
import { api } from '../api';
import type { ScreeningResult } from '../api/types';
import { ConfidenceBand } from '../components/ConfidenceBand';
import { OutcomeBadge } from '../components/OutcomeBadge';
import { sampleCases } from '../fixtures/samples';
import { paths } from '../navigation';

export function MockScreening() {
  const [result, setResult] = useState<ScreeningResult | null>(null);

  return (
    <section className="card stack" aria-labelledby="mockup-title">
      <h2 id="mockup-title">Try a sample screening</h2>
      <p>Choose an example to see how the screening result looks. No images are uploaded.</p>
      <div className="next-actions">
        {sampleCases.map((sample) => (
          <button
            key={sample.id}
            type="button"
            className="btn btn--secondary"
            aria-pressed={result?.caseId === sample.id}
            onClick={() => void api.getScreeningResult(sample.id).then(setResult)}
          >
            {sample.title}
          </button>
        ))}
      </div>
      <div aria-live="polite">
        {result && (
          <div className="stack">
            <h3>{result.caseTitle} result</h3>
            <OutcomeBadge outcome={result.outcome} />
            <ConfidenceBand
              probability={result.probability}
              tau={result.tau}
              margin={result.margin}
              outcome={result.outcome}
            />
            <p>Example result for demonstration only.</p>
            <Link className="btn btn--secondary" to={paths.hospitals}>
              Explore the care finder
            </Link>
          </div>
        )}
      </div>
    </section>
  );
}
