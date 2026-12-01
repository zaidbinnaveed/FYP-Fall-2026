import { ArrowRight, Hospital, MessageCircle, Pill } from 'lucide-react';
import { Link } from 'react-router';
import { useAssistant } from '../assistant/context';
import { Disclaimer } from '../components/Disclaimer';
import { PageHeader } from '../components/PageHeader';
import { paths } from '../navigation';
import { strings } from '../strings';

/** UC-CHT-01 placeholder: the chatbot is on hold, so there is deliberately no message input. */
export function SupportScreen() {
  const { setOpen } = useAssistant();
  return (
    <>
      <PageHeader
        title={strings.supportHeading}
        documentTitle={`${strings.supportHeading} — ${strings.appName}`}
      />
      <section aria-labelledby="chatbot-heading" className="card coming-soon">
        <span className="coming-soon-icon" aria-hidden="true">
          <MessageCircle size={28} />
        </span>
        <h2 id="chatbot-heading">{strings.chatbotHeading}</h2>
        <p className="muted">{strings.chatbotBody}</p>
        <p className="small muted">{strings.chatbotStatus}</p>
        <button type="button" className="btn btn--primary" onClick={() => setOpen(true)}>
          {strings.openAssistant}
        </button>
      </section>
      <Disclaimer />

      <section aria-labelledby="now-heading" className="section-plain">
        <h2 id="now-heading">{strings.supportNowHeading}</h2>
        <p>{strings.chatbotHelp}</p>
        <ul className="link-cards">
          <li className="card card--interactive">
            <Hospital aria-hidden="true" size={22} className="link-card-icon" />
            <div>
              <Link to={paths.hospitals} className="stretched-link">
                {strings.hospitalsLink}
              </Link>
              <p className="muted small">{strings.supportHospitalsText}</p>
            </div>
            <ArrowRight aria-hidden="true" size={18} />
          </li>
          <li className="card card--interactive">
            <Pill aria-hidden="true" size={22} className="link-card-icon" />
            <div>
              <Link to={paths.treatment} className="stretched-link">
                {strings.treatmentLink}
              </Link>
              <p className="muted small">{strings.supportTreatmentText}</p>
            </div>
            <ArrowRight aria-hidden="true" size={18} />
          </li>
        </ul>
      </section>
    </>
  );
}
