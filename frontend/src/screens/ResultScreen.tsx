import { useQuery } from '@tanstack/react-query';
import { ArrowRight, Hospital, ImageOff, MessageCircle, RotateCcw, ScanSearch } from 'lucide-react';
import { Link, useLocation, useParams } from 'react-router';
import { api } from '../api';
import { ConfidenceBand } from '../components/ConfidenceBand';
import { Disclaimer } from '../components/Disclaimer';
import { OutcomeBadge } from '../components/OutcomeBadge';
import { PageHeader } from '../components/PageHeader';
import { SourceBadge } from '../components/SourceBadge';
import { ErrorState, Skeleton } from '../components/States';
import { comparePath, paths } from '../navigation';
import { strings } from '../strings';

function fileNameFromState(state: unknown): string | null {
  if (typeof state === 'object' && state !== null && 'fileName' in state) {
    const { fileName } = state as { fileName: unknown };
    return typeof fileName === 'string' ? fileName : null;
  }
  return null;
}

/** UC-SCR-02: outcome with label + icon, p, τ, m, model version, Appendix B text, disclaimer. */
export function ResultScreen() {
  const { caseId = '' } = useParams();
  const fileName = fileNameFromState(useLocation().state);
  const result = useQuery({
    queryKey: ['result', caseId],
    queryFn: () => api.getScreeningResult(caseId),
  });
  const documentTitle = `${strings.resultHeading} — ${strings.appName}`;

  if (result.isPending) {
    return (
      <>
        <PageHeader title={strings.resultHeading} documentTitle={documentTitle} />
        <div className="card">
          <Skeleton lines={4} />
        </div>
      </>
    );
  }

  if (result.isError) {
    return (
      <>
        <PageHeader title={strings.resultHeading} documentTitle={documentTitle} />
        <ErrorState onRetry={() => void result.refetch()} />
      </>
    );
  }

  const data = result.data;
  if (!data) {
    return (
      <>
        <PageHeader title={strings.resultHeading} documentTitle={documentTitle} />
        <div className="state state--empty">
          <p role="alert">{strings.resultNotFound}</p>
          <Link className="btn btn--primary" to={paths.upload}>
            {strings.newScreening}
          </Link>
        </div>
      </>
    );
  }

  const referral = data.outcome !== 'non_oscc';

  return (
    <>
      <PageHeader
        title={strings.resultHeading}
        documentTitle={documentTitle}
        lead={
          fileName
            ? strings.resultFromFile(fileName, data.caseTitle)
            : strings.resultFromSample(data.caseTitle)
        }
      />

      <div className="result-layout">
        <div className="stack">
          <section
            className={`card result-card result-card--${data.outcome}`}
            aria-labelledby="outcome-heading"
            data-testid="result-card"
          >
            <div className="result-card-head">
              <h2 id="outcome-heading" className="result-outcome">
                <OutcomeBadge outcome={data.outcome} size="lg" />
              </h2>
              <SourceBadge source="sample" />
            </div>
            <p className="outcome-text" data-testid="outcome-text">
              {strings.outcomeText[data.outcome]}
            </p>
            <ConfidenceBand
              probability={data.probability}
              tau={data.tau}
              margin={data.margin}
              outcome={data.outcome}
            />
            <dl className="facts">
              <div>
                <dt>{strings.probabilityLabel}</dt>
                <dd className="num">{data.probability.toFixed(3)}</dd>
              </div>
              <div>
                <dt>{strings.thresholdLabel}</dt>
                <dd className="num">{data.tau.toFixed(3)}</dd>
              </div>
              <div>
                <dt>{strings.marginLabel}</dt>
                <dd className="num">{data.margin.toFixed(3)}</dd>
              </div>
              <div>
                <dt>{strings.outcomeRuleLabel}</dt>
                <dd>{strings.outcomeRule[data.outcome]}</dd>
              </div>
              <div>
                <dt>{strings.modelVersionLabel}</dt>
                <dd>
                  <code>{data.modelVersion}</code>
                </dd>
              </div>
            </dl>
          </section>
          <Disclaimer />
        </div>

        <div className="stack">
          <section aria-labelledby="explanation-heading" className="card">
            <h2 id="explanation-heading" className="card-title">
              {strings.explanationHeading}
            </h2>
            <figure className="image-frame" data-testid="explanation-placeholder">
              <div className="image-frame-inner">
                <ImageOff aria-hidden="true" size={32} />
                <p>{strings.explanationPlaceholder}</p>
              </div>
              <figcaption className="muted small">{strings.explanationCaption}</figcaption>
            </figure>
          </section>

          <section aria-labelledby="next-heading" className="card">
            <h2 id="next-heading" className="card-title">
              {strings.nextStepsHeading}
            </h2>
            <div className="next-actions">
              {referral ? (
                <Link className="btn btn--primary btn--block" to={paths.hospitals}>
                  <Hospital aria-hidden="true" size={18} />
                  {strings.findHospitalsPrompt}
                  <ArrowRight aria-hidden="true" size={18} />
                </Link>
              ) : (
                <Link className="btn btn--secondary btn--block" to={paths.hospitals}>
                  <Hospital aria-hidden="true" size={18} />
                  {strings.hospitalsLink}
                </Link>
              )}
              <Link className="btn btn--secondary btn--block" to={paths.support}>
                <MessageCircle aria-hidden="true" size={18} />
                {strings.supportLink}
              </Link>
              <Link className="btn btn--ghost btn--block" to={comparePath(data.caseId)}>
                <ScanSearch aria-hidden="true" size={18} />
                {strings.compareLink}
              </Link>
              <Link className="btn btn--ghost btn--block" to={paths.upload}>
                <RotateCcw aria-hidden="true" size={18} />
                {strings.newScreening}
              </Link>
            </div>
          </section>
        </div>
      </div>
    </>
  );
}
