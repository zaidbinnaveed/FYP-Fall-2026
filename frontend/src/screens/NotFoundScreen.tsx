import { Link } from 'react-router';
import { paths } from '../navigation';
import { strings } from '../strings';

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
