import { ExternalLink, LocateFixed, MapPin, Search, Sparkles } from 'lucide-react';
import { useState, type FormEvent } from 'react';
import { PageHeader } from '../components/PageHeader';
import { nearbyOncologyUrl, mapsUrl, roundCoord } from '../domain/location';
import { strings } from '../strings';

const t = strings.location;

type Status = 'idle' | 'locating' | 'ready' | 'error';

export function HospitalsScreen() {
  const [status, setStatus] = useState<Status>('idle');
  const [coords, setCoords] = useState<{ lat: string; lng: string } | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [city, setCity] = useState('');

  function locate() {
    if (!('geolocation' in navigator) || !window.isSecureContext) {
      setStatus('error');
      setMessage(t.unsupported);
      return;
    }
    setStatus('locating');
    setMessage(null);
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setCoords({ lat: roundCoord(pos.coords.latitude), lng: roundCoord(pos.coords.longitude) });
        setStatus('ready');
      },
      (err) => {
        setStatus('error');
        setMessage(err.code === 1 ? t.denied : err.code === 3 ? t.timeout : t.unavailable);
      },
      { enableHighAccuracy: false, timeout: 15000, maximumAge: 600000 },
    );
  }

  function searchCity(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!city.trim()) return;
    window.open(mapsUrl(`oncology hospital near ${city.trim()}`), '_blank', 'noopener,noreferrer');
  }

  return (
    <>
      <PageHeader
        title={t.heading}
        documentTitle={`${t.heading} — ${strings.appName}`}
        lead={t.lead}
      />
      <div className="care-layout">
        <section className="card care-card" aria-labelledby="consent-heading">
          <div className="care-card-head">
            <span className="feature-icon" aria-hidden="true">
              <MapPin size={20} />
            </span>
            <h2 id="consent-heading" className="card-title">
              {t.consentHeading}
            </h2>
          </div>
          <p className="muted">{t.consentText}</p>
          <div>
            <button
              type="button"
              className="btn btn--primary"
              onClick={locate}
              disabled={status === 'locating'}
            >
              <LocateFixed aria-hidden="true" size={18} />
              {status === 'locating' ? t.locating : t.useLocation}
            </button>
          </div>
          <div aria-live="polite">
            {status === 'error' && message && (
              <p className="field-error" role="alert">
                {message}
              </p>
            )}
            {coords && (
              <div className="care-result">
                <p className="care-coords" data-testid="coords">
                  {t.coords(coords.lat, coords.lng)}
                </p>
                <a
                  className="btn btn--primary btn--lg"
                  href={nearbyOncologyUrl(coords.lat, coords.lng)}
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  <ExternalLink aria-hidden="true" size={18} />
                  {t.openMaps}
                  <span className="visually-hidden"> {t.opensNewTab}</span>
                </a>
              </div>
            )}
          </div>
          <form className="care-city" onSubmit={searchCity}>
            <div className="field">
              <label htmlFor="care-city">{t.cityLabel}</label>
              <div className="input-group">
                <input
                  id="care-city"
                  className="input"
                  value={city}
                  placeholder={t.cityPlaceholder}
                  onChange={(e) => setCity(e.target.value)}
                />
                <button type="submit" className="btn btn--secondary" disabled={!city.trim()}>
                  <Search aria-hidden="true" size={16} />
                  {t.citySubmit}
                </button>
              </div>
            </div>
          </form>
          <p className="small muted">{t.disclaimer}</p>
        </section>

        <section className="card care-fyp2" aria-labelledby="fyp2-heading">
          <span className="badge badge--warning">
            <Sparkles aria-hidden="true" size={12} />
            {strings.fyp2}
          </span>
          <h2 id="fyp2-heading" className="card-title">
            {t.fyp2Heading}
          </h2>
          <p className="muted">{t.fyp2Text}</p>
          <ol className="care-ghost" aria-hidden="true">
            {[1, 2, 3].map((i) => (
              <li key={i}>
                <span className="skeleton" />
                <span className="skeleton" />
              </li>
            ))}
          </ol>
        </section>
      </div>
    </>
  );
}
