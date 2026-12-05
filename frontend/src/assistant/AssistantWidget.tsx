import { ArrowUpRight, Hospital, Send, Sparkles, X } from 'lucide-react';
import { useCallback, useEffect, useId, useRef, useState, type FormEvent } from 'react';
import { Link, useLocation, useNavigate } from 'react-router';
import { useAuth } from '../auth/context';
import { ApiError } from '../api/http';
import { asterNavigationOnly } from '../mockupMode';
import { paths } from '../navigation';
import { strings } from '../strings';
import { askAssistant, type DoneEvent, type Turn } from './client';
import { useAssistant } from './context';
import { RichText } from './RichText';
import { isSiteDestination, requestedDestination } from './siteNavigation';

const t = strings.assistant;

interface Message extends Turn {
  id: string;
  done?: DoneEvent;
  error?: boolean;
}

let counter = 0;
const nextId = () => `m${(counter += 1)}`;

export function AssistantWidget() {
  const { user } = useAuth();
  return <AssistantConversation key={user?.user_id ?? 'guest'} />;
}

function AssistantConversation() {
  const { open, setOpen, screening, pending, clearPending } = useAssistant();
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [busy, setBusy] = useState(false);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const logRef = useRef<HTMLDivElement>(null);
  const abortRef = useRef<AbortController | null>(null);
  const titleId = useId();
  const greetingId = useId();
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const [sharedResult, setSharedResult] = useState<typeof screening>(null);
  const sharingResult = screening !== null && sharedResult === screening;

  useEffect(() => {
    if (open) inputRef.current?.focus();
  }, [open]);

  useEffect(() => {
    const log = logRef.current;
    if (log) log.scrollTop = log.scrollHeight;
  }, [messages]);

  useEffect(() => () => abortRef.current?.abort(), []);

  const send = useCallback(
    async (text: string) => {
      const content = text.trim();
      if (!content || busy) return;
      const destination = requestedDestination(content);
      if (destination) {
        setMessages((previous) => [
          ...previous,
          { id: nextId(), role: 'user', content },
          {
            id: nextId(),
            role: 'assistant',
            content:
              'Opened ' +
              destination.label +
              ('comingSoon' in destination ? '. This service is coming soon.' : '.'),
          },
        ]);
        setInput('');
        void navigate(destination.path);
        return;
      }
      if (asterNavigationOnly) {
        setMessages((previous) => [
          ...previous,
          { id: nextId(), role: 'user', content },
          {
            id: nextId(),
            role: 'assistant',
            content:
              'I can help you navigate this preview. Try "Open research" or choose a destination below. Live AI answers are planned for FYP II.',
          },
        ]);
        setInput('');
        return;
      }
      const history: Turn[] = (sharedResult && !sharingResult ? [] : messages)
        .filter((m) => !m.error && m.content)
        .map(({ role, content: c }) => ({ role, content: c }));
      const userMsg: Message = { id: nextId(), role: 'user', content };
      const reply: Message = { id: nextId(), role: 'assistant', content: '' };
      setMessages((prev) => [...prev, userMsg, reply]);
      setInput('');
      setBusy(true);
      const controller = new AbortController();
      abortRef.current = controller;
      const update = (patch: Partial<Message>) =>
        setMessages((prev) => prev.map((m) => (m.id === reply.id ? { ...m, ...patch } : m)));
      let streamed = '';
      try {
        const done = await askAssistant(
          content,
          history,
          sharingResult ? screening : null,
          (delta) => {
            streamed += delta;
            update({ content: streamed });
          },
          controller.signal,
          isSiteDestination(pathname) ? pathname : undefined,
        );
        update({ content: done.content, done });
      } catch (error) {
        const retry =
          error instanceof ApiError && error.code === 'RATE_LIMITED'
            ? Number(
                (error.details as { retry_after_seconds?: number } | null)?.retry_after_seconds ??
                  30,
              )
            : null;
        update({ content: retry !== null ? t.rateLimited(retry) : t.failed, error: true });
        setInput(content);
      } finally {
        setBusy(false);
      }
    },
    [busy, messages, navigate, pathname, screening, sharedResult, sharingResult],
  );

  useEffect(() => {
    if (!open || !pending || busy) return undefined;
    const text = pending;
    const timer = window.setTimeout(() => {
      clearPending();
      void send(text);
    }, 0);
    return () => window.clearTimeout(timer);
  }, [open, pending, busy, clearPending, send]);

  function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void send(input);
  }

  if (!open) {
    return (
      <button
        type="button"
        className="assistant-fab"
        onClick={() => setOpen(true)}
        aria-label={t.open}
        title={t.open}
      >
        <Sparkles aria-hidden="true" size={19} />
        <span>{t.title}</span>
      </button>
    );
  }

  return (
    <section
      className="assistant-panel"
      role="dialog"
      aria-modal="false"
      aria-labelledby={titleId}
      onKeyDown={(e) => {
        if (e.key === 'Escape') setOpen(false);
      }}
    >
      <div className="assistant-head">
        <span className="assistant-avatar" aria-hidden="true">
          <Sparkles size={20} />
        </span>
        <div className="assistant-head-text">
          <h2 id={titleId}>{t.title}</h2>
          <p>{asterNavigationOnly ? 'Site guide' : t.subtitle}</p>
        </div>
        {messages.length > 0 && (
          <button
            className="btn btn--ghost btn--sm"
            type="button"
            disabled={busy}
            onClick={() => {
              setMessages([]);
              setInput('');
              setSharedResult(null);
            }}
          >
            New chat
          </button>
        )}
        <button
          type="button"
          className="icon-button"
          aria-label={t.close}
          onClick={() => setOpen(false)}
        >
          <X aria-hidden="true" size={20} />
        </button>
      </div>

      <div
        className="assistant-log"
        ref={logRef}
        role="log"
        aria-live="polite"
        aria-relevant="additions text"
      >
        {messages.length === 0 && (
          <section className="assistant-welcome" aria-labelledby={greetingId}>
            <span className="assistant-welcome-mark" aria-hidden="true">
              <Sparkles size={26} />
            </span>
            <h3 id={greetingId}>How may I help you?</h3>
            <p>
              {asterNavigationOnly
                ? 'I can take you to sample screening, research, or Find Care. Live AI answers are planned for FYP II.'
                : t.intro}
            </p>
          </section>
        )}
        {messages.map((m) => (
          <div
            key={m.id}
            className={`assistant-msg assistant-msg--${m.role}${m.error ? ' assistant-msg--error' : ''}`}
          >
            {m.role === 'assistant' ? (
              m.content ? (
                <RichText text={m.content} />
              ) : (
                <p className="assistant-typing">{t.thinking}</p>
              )
            ) : (
              <p>{m.content}</p>
            )}
            {m.done?.route === 'answer' && navigator.clipboard && (
              <button
                className="btn btn--ghost btn--sm"
                type="button"
                onClick={() => {
                  void navigator.clipboard.writeText(m.content).catch(() => setInput(m.content));
                }}
              >
                Copy response
              </button>
            )}
            {m.error && m === messages.at(-1) && (
              <button
                className="btn btn--secondary btn--sm"
                type="button"
                disabled={busy || !input.trim()}
                onClick={() => void send(input)}
              >
                Retry
              </button>
            )}
            {m.done && m.done.helplines.length > 0 && (
              <div className="assistant-helplines">
                <p>
                  <strong>{t.helplines}</strong>
                </p>
                <ul>
                  {m.done.helplines.map((h) => (
                    <li key={h}>{h}</li>
                  ))}
                </ul>
              </div>
            )}
            {m.done && m.done.links.length > 0 && (
              <ul className="assistant-links">
                {m.done.links
                  .filter((link) => isSiteDestination(link.path))
                  .map((l) => (
                    <li key={l.path}>
                      <Link to={l.path} onClick={() => setOpen(false)}>
                        {l.label}
                      </Link>
                    </li>
                  ))}
              </ul>
            )}
            {m.done?.proposed_action && isSiteDestination(m.done.proposed_action.path) && (
              <button
                type="button"
                className="btn btn--primary btn--sm assistant-action"
                onClick={() => {
                  setOpen(false);
                  void navigate(m.done?.proposed_action?.path ?? '/hospitals');
                }}
              >
                <Hospital aria-hidden="true" size={16} />
                {m.done.proposed_action.label}
              </button>
            )}
          </div>
        ))}
      </div>

      <div className="assistant-quick">
        {asterNavigationOnly &&
          [
            { path: paths.screening, label: 'Sample Screening' },
            { path: paths.research, label: 'Research & Insights' },
            { path: paths.hospitals, label: 'Find Care' },
            { path: paths.register, label: 'Sign Up' },
          ].map((item) => (
            <Link
              className="chip-button"
              key={item.path}
              to={item.path}
              onClick={() => setOpen(false)}
            >
              {item.label}
            </Link>
          ))}
        {screening && (
          <label className="small">
            <input
              type="checkbox"
              checked={sharingResult}
              disabled={busy}
              onChange={(event) => {
                setSharedResult(event.target.checked ? screening : null);
                if (!event.target.checked) setMessages([]);
              }}
            />
            Share model, score and outcome with Aster's AI provider
          </label>
        )}
        {sharingResult && (
          <button
            type="button"
            className="chip-button chip-button--accent"
            disabled={busy}
            onClick={() => void send(t.explainPrompt)}
          >
            <Sparkles aria-hidden="true" size={14} />
            {t.explainResult}
          </button>
        )}
        {!asterNavigationOnly && messages.length === 0 && (
          <button
            type="button"
            className="chip-button"
            onClick={() => void send('Open the model page')}
          >
            <ArrowUpRight size={14} aria-hidden="true" />
            Open screening
          </button>
        )}
        {!asterNavigationOnly &&
          messages.length === 0 &&
          t.quick.map((q) => (
            <button
              key={q}
              type="button"
              className="chip-button"
              disabled={busy}
              onClick={() => void send(q)}
            >
              {q}
            </button>
          ))}
      </div>

      <form className="assistant-form" onSubmit={onSubmit}>
        <label htmlFor="assistant-input" className="visually-hidden">
          {t.inputLabel}
        </label>
        <textarea
          id="assistant-input"
          ref={inputRef}
          className="input assistant-input"
          rows={2}
          maxLength={2000}
          placeholder={asterNavigationOnly ? 'Try "Open research"' : t.placeholder}
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) {
              e.preventDefault();
              void send(input);
            }
          }}
        />
        <button
          type="submit"
          className="btn btn--primary assistant-send"
          disabled={busy || !input.trim()}
          aria-label={t.send}
        >
          <Send aria-hidden="true" size={18} />
        </button>
      </form>
      <p className="assistant-foot">Educational support only. {t.imagesNever}</p>
    </section>
  );
}
