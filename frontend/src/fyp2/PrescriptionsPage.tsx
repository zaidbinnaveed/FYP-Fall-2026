import { Camera, FileText, ShieldCheck, Sparkles } from 'lucide-react';
import { Link } from 'react-router';
import { PageHeader } from '../components/PageHeader';
import { CameraScan } from './CameraScan';
import { fyp2Copy } from './copy';
import { Fyp2Badge, Fyp2Banner } from './Fyp2Badge';
import { PdfUpload } from './PdfUpload';
import './fyp2.css';

export function PrescriptionsPage() {
  const copy = fyp2Copy.prescriptions;
  return (
    <div className="fyp2">
      <Fyp2Banner />
      <PageHeader
        title={copy.heading}
        documentTitle={`${copy.heading} — ${fyp2Copy.appName}`}
        lead={copy.lead}
      />

      <div className="fyp2-local" role="note">
        <ShieldCheck aria-hidden="true" size={20} className="fyp2-local-icon" />
        <p>
          <strong>{copy.localOnly}</strong>
        </p>
      </div>

      <div className="fyp2-columns">
        <section className="card" aria-labelledby="pdf-heading">
          <h2 id="pdf-heading" className="card-title fyp2-card-title">
            <FileText aria-hidden="true" size={20} />
            {copy.pdfHeading}
          </h2>
          <PdfUpload />
        </section>

        <section className="card" aria-labelledby="camera-heading">
          <h2 id="camera-heading" className="card-title fyp2-card-title">
            <Camera aria-hidden="true" size={20} />
            {copy.cameraHeading}
          </h2>
          <CameraScan />
        </section>
      </div>

      <section className="card fyp2-extract" aria-labelledby="extract-heading">
        <div className="fyp2-extract-head">
          <h2 id="extract-heading" className="card-title fyp2-card-title">
            <Sparkles aria-hidden="true" size={20} />
            {copy.extract}
          </h2>
          <Fyp2Badge />
        </div>
        <p id="extract-note">{copy.extractNote}</p>
        <div className="fyp2-actions">
          <span title={copy.extractNote}>
            <button
              type="button"
              className="btn btn--primary"
              disabled
              aria-disabled="true"
              aria-describedby="extract-note"
            >
              <Sparkles aria-hidden="true" size={16} />
              {copy.extract}
            </button>
          </span>
          <Link to="/treatment" className="btn btn--secondary">
            {copy.treatmentLink}
          </Link>
        </div>
      </section>
    </div>
  );
}
