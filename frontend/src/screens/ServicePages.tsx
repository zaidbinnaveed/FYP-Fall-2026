import { mockupMode } from '../mockupMode';
import { useQuery } from '@tanstack/react-query';
import { CalendarClock } from 'lucide-react';
import { useState, type FormEvent } from 'react';
import { Link } from 'react-router';
import { ApiError, postJson, request } from '../api/http';
import { comingSoon, upcoming } from '../features';
import { paths } from '../navigation';

const mailbox = 'zaidbinnaveed04@gmail.com';
const categories = [
  'General inquiry',
  'Technical support',
  'Research question',
  'Feedback',
  'Feature suggestion',
  'Partnership inquiry',
];

export function UpcomingPage({ feature }: { feature?: (typeof upcoming)[number] }) {
  return (
    <section className="card section product-panel">
      <CalendarClock aria-hidden="true" />
      <h1>{feature?.label ?? 'My Care'}</h1>
      <span className="badge badge--warning">{comingSoon}</span>
      <p>
        {feature?.description ??
          'Explore planned tools for managing appointments, prescriptions, and your care schedule.'}
      </p>
      {feature ? (
        <>
          <h2>Planned capabilities</h2>
          <ul>
            {feature.capabilities.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </>
      ) : (
        <ul>
          {upcoming.map((item) => (
            <li key={item.path}>
              <Link to={item.path}>{item.label}</Link>
            </li>
          ))}
        </ul>
      )}
      <div className="product-links">
        <Link className="btn btn--primary" to={paths.hospitals}>
          Find Care
        </Link>
        <Link to={paths.contact}>Contact Us</Link>
        {feature && <Link to={paths.fyp2}>Back to My Care</Link>}
      </div>
    </section>
  );
}

export function PolicyPage({ privacy = false }: { privacy?: boolean }) {
  return (
    <section className="card section product-panel">
      <h1>{privacy ? 'Privacy' : 'Terms of Use'}</h1>
      {privacy ? (
        <>
          <p>
            Account information is used for sign-in and session management. Session cookies are used
            to keep you signed in.
          </p>
          <p>
            Screening uploads are processed by the screening service. Only use images you have
            permission to share and remove identifying information before uploading.
          </p>
          <p>
            Aster sends text and recent conversation history to Groq. If you opt in, it also sends
            the model, score, decision thresholds and outcome. Aster receives no image files. Avoid
            entering personal or medical details.
          </p>
          <p>
            Find Care opens Google Maps with the city or approximate location you choose. Contact
            inquiries are sent to the platform support mailbox.
          </p>
        </>
      ) : (
        <>
          <p>
            Use this platform for research and education. Screening results and assistant responses
            cannot diagnose disease or replace professional medical advice.
          </p>
          <p>
            Upload only supported tissue images you are authorized to use. Find Care uses Google
            Maps for facility search.
          </p>
        </>
      )}
      <Link to={paths.contact}>Questions? Contact us</Link>
    </section>
  );
}

export function ContactPage() {
  const config = useQuery({
    queryKey: ['contact-config'],
    enabled: !mockupMode,
    queryFn: () => request<{ enabled: boolean }>('/contact/config'),
    retry: false,
  });
  const [error, setError] = useState('');
  const [status, setStatus] = useState<'idle' | 'sending' | 'sent' | 'error'>('idle');

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    setError('');
    setStatus('sending');
    try {
      const receipt = await postJson<{ accepted: boolean }>(
        '/contact',
        Object.fromEntries(new FormData(form)),
      );
      if (!receipt.accepted) throw new Error('Missing delivery acceptance');
      form.reset();
      setStatus('sent');
    } catch (cause) {
      setStatus('error');
      setError(
        cause instanceof ApiError && cause.status === 429
          ? 'Too many inquiries. Please wait before sending another message.'
          : cause instanceof ApiError && cause.status === 422
            ? 'Check the form fields and try again.'
            : 'Your inquiry could not be sent. Please try again later or use the email link.',
      );
    }
  }

  return (
    <section className="card section product-panel">
      <h1>Contact Us</h1>
      <p>Get in touch about technical support, research, or feedback.</p>
      <p id="contact-notice">
        Keep medical records and sensitive information out of your message. For urgent medical
        needs, use your local emergency service.
      </p>
      <p>
        Email <a href={`mailto:${mailbox}`}>{mailbox}</a>
      </p>
      {config.data?.enabled ? (
        <form
          className="stack"
          aria-describedby="contact-notice"
          onSubmit={(event) => void submit(event)}
        >
          <label className="field">
            Full name
            <input className="input" name="name" autoComplete="name" required maxLength={120} />
          </label>
          <label className="field">
            Email address
            <input
              className="input"
              type="email"
              name="email"
              autoComplete="email"
              required
              maxLength={254}
            />
          </label>
          <label className="field">
            Subject
            <input className="input" name="subject" required maxLength={140} />
          </label>
          <label className="field">
            Inquiry category
            <select className="input" name="category">
              {categories.map((category) => (
                <option key={category}>{category}</option>
              ))}
            </select>
          </label>
          <label className="field">
            Message
            <textarea
              className="input"
              name="message"
              required
              minLength={10}
              maxLength={4000}
              rows={6}
            />
          </label>
          <div hidden>
            <label>
              Website
              <input name="website" tabIndex={-1} autoComplete="off" />
            </label>
          </div>
          <button className="btn btn--primary" disabled={status === 'sending'}>
            {status === 'sending' ? 'Sending...' : 'Send inquiry'}
          </button>
          {status === 'sent' && <p role="status">The mail service accepted your inquiry.</p>}
          {status === 'error' && <p role="alert">{error}</p>}
        </form>
      ) : (
        <p role="status">
          {config.isPending && !mockupMode
            ? 'Checking contact form availability...'
            : 'The contact form is currently unavailable. Please use the email link above.'}
        </p>
      )}
    </section>
  );
}
