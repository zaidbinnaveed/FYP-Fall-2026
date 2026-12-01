import { BellRing, CalendarClock, FileText } from 'lucide-react';
import type { ReactNode } from 'react';
import { Link } from 'react-router';
import { PageHeader } from '../components/PageHeader';
import { fyp2Copy } from './copy';
import { Fyp2Badge, Fyp2Banner } from './Fyp2Badge';
import './fyp2.css';

const ITEMS: { key: keyof typeof fyp2Copy.hub.items; to: string; icon: ReactNode }[] = [
  { key: 'appointments', to: '/fyp2/appointments', icon: <CalendarClock aria-hidden="true" /> },
  { key: 'prescriptions', to: '/fyp2/prescriptions', icon: <FileText aria-hidden="true" /> },
  { key: 'reminders', to: '/fyp2/reminders', icon: <BellRing aria-hidden="true" /> },
];

export function Fyp2Hub() {
  const copy = fyp2Copy.hub;
  return (
    <div className="fyp2">
      <Fyp2Banner />
      <PageHeader
        title={copy.heading}
        documentTitle={`${copy.heading} — ${fyp2Copy.appName}`}
        lead={copy.lead}
      />
      <ul className="fyp2-hub">
        {ITEMS.map((item) => {
          const text = copy.items[item.key];
          return (
            <li key={item.key} className="card card--interactive fyp2-hub-card">
              <span className="fyp2-hub-icon">{item.icon}</span>
              <h2 className="card-title">
                <Link to={item.to} className="stretched-link">
                  {text.title}
                </Link>
              </h2>
              <p>{text.description}</p>
              <div className="fyp2-hub-foot">
                <Fyp2Badge />
                <span className="fyp2-hub-open" aria-hidden="true">
                  {copy.open} →
                </span>
              </div>
            </li>
          );
        })}
      </ul>
    </div>
  );
}
