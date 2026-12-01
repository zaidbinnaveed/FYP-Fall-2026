import { ArrowRight, Hospital, ScanSearch, Upload } from 'lucide-react';
import { Link } from 'react-router';
import { paths } from '../navigation';
import { strings } from '../strings';

const FEATURE_ICONS = [Upload, ScanSearch, Hospital];

export function HomeScreen() {
  return (
    <>
      <title>{strings.appName}</title>
      <section className="hero">
        <h1>{strings.homeHeading}</h1>
        <p className="lead">{strings.homeIntro}</p>
        <p className="muted">{strings.homeDemoNote}</p>
        <p className="actions">
          <Link className="btn btn--primary btn--lg" to={paths.login}>
            {strings.homeStart}
            <ArrowRight aria-hidden="true" size={18} />
          </Link>
          <Link className="btn btn--secondary btn--lg" to={paths.upload}>
            {strings.homeSkipLogin}
          </Link>
        </p>
      </section>
      <ul className="feature-grid">
        {strings.homeFeatures.map((f, i) => {
          const Icon = FEATURE_ICONS[i] ?? Upload;
          return (
            <li key={f.title} className="card feature">
              <span className="feature-icon" aria-hidden="true">
                <Icon size={20} />
              </span>
              <h2 className="card-title">{f.title}</h2>
              <p className="muted">{f.text}</p>
            </li>
          );
        })}
      </ul>
    </>
  );
}

export function NotFoundScreen() {
  return (
    <section className="card narrow-card">
      <title>{`${strings.notFoundHeading} — ${strings.appName}`}</title>
      <h1>{strings.notFoundHeading}</h1>
      <p className="muted">{strings.notFoundBody}</p>
      <Link className="btn btn--primary" to={paths.home}>
        {strings.backHome}
      </Link>
    </section>
  );
}
