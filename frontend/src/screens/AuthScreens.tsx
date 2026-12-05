import { useQuery } from '@tanstack/react-query';
import { Eye, EyeOff, KeyRound, LogIn, MailCheck, UserPlus } from 'lucide-react';
import { useEffect, useId, useRef, useState, type FormEvent, type ReactNode } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router';
import { authApi, meetsPolicy, passwordStrength } from '../api/auth';
import { API_BASE, ApiError } from '../api/http';
import { useAuth } from '../auth/context';
import { formatPkt } from '../domain/format';
import { paths } from '../navigation';
import { strings } from '../strings';

const t = strings.auth;

function errorText(error: unknown): string {
  if (error instanceof ApiError) {
    if (error.code === 'ACCOUNT_LOCKED') {
      const until = (error.details as { locked_until?: string } | null)?.locked_until;
      return until
        ? `${t.errors.ACCOUNT_LOCKED} ${formatPkt(until)} (PKT).`
        : (t.errors.ACCOUNT_LOCKED ?? '');
    }
    return t.errors[error.code] ?? error.message ?? t.errors.fallback ?? '';
  }
  return t.errors.fallback ?? '';
}

function AuthCard({
  icon,
  title,
  lead,
  children,
}: {
  icon: ReactNode;
  title: string;
  lead?: string;
  children: ReactNode;
}) {
  return (
    <section className="card auth-card">
      <title>{`${title} — ${strings.appName}`}</title>
      <span className="auth-icon" aria-hidden="true">
        {icon}
      </span>
      <h1>{title}</h1>
      {lead && <p className="muted">{lead}</p>}
      {children}
    </section>
  );
}

function Field({
  id,
  label,
  type = 'text',
  value,
  onChange,
  autoComplete,
  describedBy,
  invalid,
}: {
  id: string;
  label: string;
  type?: string;
  value: string;
  onChange: (v: string) => void;
  autoComplete?: string;
  describedBy?: string;
  invalid?: boolean;
}) {
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      <input
        id={id}
        className="input"
        type={type}
        autoComplete={autoComplete}
        value={value}
        aria-describedby={describedBy}
        aria-invalid={invalid ? true : undefined}
        onChange={(e) => onChange(e.target.value)}
      />
    </div>
  );
}

function PasswordField({
  id,
  label,
  value,
  onChange,
  autoComplete,
  describedBy,
  invalid,
}: {
  id: string;
  label: string;
  value: string;
  onChange: (v: string) => void;
  autoComplete: string;
  describedBy?: string;
  invalid?: boolean;
}) {
  const [visible, setVisible] = useState(false);
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      <div className="input-group">
        <input
          id={id}
          className="input"
          type={visible ? 'text' : 'password'}
          autoComplete={autoComplete}
          value={value}
          aria-describedby={describedBy}
          aria-invalid={invalid ? true : undefined}
          onChange={(e) => onChange(e.target.value)}
        />
        <button
          type="button"
          className="icon-button input-addon"
          aria-label={visible ? t.hidePassword : t.showPassword}
          aria-pressed={visible}
          onClick={() => setVisible((v) => !v)}
        >
          {visible ? <EyeOff aria-hidden="true" size={18} /> : <Eye aria-hidden="true" size={18} />}
        </button>
      </div>
    </div>
  );
}

function StrengthMeter({ password }: { password: string }) {
  const score = passwordStrength(password);
  return (
    <div className="strength" data-score={score}>
      <div className="strength-bars" aria-hidden="true">
        {[1, 2, 3, 4].map((i) => (
          <span key={i} className={i <= score ? 'strength-bar strength-bar--on' : 'strength-bar'} />
        ))}
      </div>
      <p className="small muted" aria-live="polite">
        {t.strengthLabel}: <strong>{t.strength[score]}</strong>
      </p>
    </div>
  );
}

interface GoogleId {
  accounts: {
    id: {
      initialize(
        options: { client_id: string } & (
          | { ux_mode: 'redirect'; login_uri: string }
          | { ux_mode: 'popup'; callback: (response: { credential: string }) => void }
        ),
      ): void;
      renderButton(el: HTMLElement, options: Record<string, string | number>): void;
    };
  };
}

function loadGoogleScript(): Promise<GoogleId> {
  const existing = (window as unknown as { google?: GoogleId }).google;
  if (existing?.accounts?.id) return Promise.resolve(existing);
  return new Promise((resolve, reject) => {
    const script = document.createElement('script');
    script.src = 'https://accounts.google.com/gsi/client';
    script.async = true;
    script.onload = () => {
      const g = (window as unknown as { google?: GoogleId }).google;
      if (g?.accounts?.id) resolve(g);
      else reject(new Error('Google Identity Services did not load'));
    };
    script.onerror = () => reject(new Error('Google Identity Services did not load'));
    document.head.appendChild(script);
  });
}

function GoogleButton({ onError }: { onError: (message: string) => void }) {
  const config = useQuery({
    queryKey: ['auth-config'],
    queryFn: () => authApi.config(),
    retry: false,
  });
  const target = useRef<HTMLDivElement>(null);
  const [redirect, setRedirect] = useState(false);
  const { signIn } = useAuth();
  const navigate = useNavigate();
  const clientId = config.data?.google_client_id ?? null;

  useEffect(() => {
    if (!clientId || !target.current) return;
    let cancelled = false;
    void loadGoogleScript()
      .then((g) => {
        if (cancelled || !target.current) return;
        target.current.replaceChildren();
        g.accounts.id.initialize(
          redirect
            ? {
                client_id: clientId,
                ux_mode: 'redirect',
                login_uri: new URL(`${API_BASE}/auth/google/callback`, window.location.origin).href,
              }
            : {
                client_id: clientId,
                ux_mode: 'popup',
                callback: (response) => {
                  if (cancelled) return;
                  void authApi
                    .google(response.credential)
                    .then(async (user) => {
                      signIn(user);
                      await navigate(paths.screening);
                    })
                    .catch((error: unknown) => onError(errorText(error)));
                },
              },
        );
        g.accounts.id.renderButton(target.current, {
          theme: 'outline',
          size: 'large',
          text: 'continue_with',
          shape: 'rectangular',
          width: Math.min(target.current.clientWidth || 320, 320),
        });
      })
      .catch(() => onError(t.errors.GOOGLE_TOKEN_INVALID ?? ''));
    return () => {
      cancelled = true;
    };
  }, [clientId, navigate, onError, redirect, signIn]);

  if (config.isPending) return <p className="small muted">{t.googleLoading}</p>;
  if (!clientId) {
    return (
      <button
        type="button"
        className="btn btn--secondary btn--block"
        disabled
        aria-describedby="google-off"
      >
        <span className="google-g" aria-hidden="true">
          G
        </span>
        Continue with Google
        <span id="google-off" className="visually-hidden">
          {t.googleNotConfigured}
        </span>
      </button>
    );
  }
  return (
    <>
      <div key={String(redirect)} ref={target} className="google-slot" />
      <button
        type="button"
        className="btn btn--ghost btn--sm"
        onClick={() => setRedirect(!redirect)}
      >
        {redirect ? 'Use pop-up Google sign-in' : 'Use full-page Google sign-in'}
      </button>
      {redirect && (
        <p className="small muted" role="status">
          Select Continue with Google to sign in in this tab.
        </p>
      )}
    </>
  );
}

function GoogleSection({ onError }: { onError: (m: string) => void }) {
  const config = useQuery({
    queryKey: ['auth-config'],
    queryFn: () => authApi.config(),
    retry: false,
  });
  return (
    <>
      <div className="divider">
        <span>{t.or}</span>
      </div>
      <GoogleButton onError={onError} />
      {!config.isPending && !config.data?.google_client_id && (
        <p role="status" className="small muted center">
          {config.isError
            ? 'Could not check Google sign-in availability. Reload the page to try again.'
            : t.googleNotConfigured}
        </p>
      )}
    </>
  );
}

export function LoginScreen() {
  const [params] = useSearchParams();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [needsVerify, setNeedsVerify] = useState(false);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const { signIn } = useAuth();
  const navigate = useNavigate();

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setNotice(null);
    setBusy(true);
    try {
      signIn(await authApi.login(email.trim(), password));
      await navigate(paths.screening);
    } catch (err) {
      setError(errorText(err));
      setNeedsVerify(err instanceof ApiError && err.code === 'ACCOUNT_PENDING_VERIFICATION');
    } finally {
      setBusy(false);
    }
  }

  async function resend() {
    setNotice(null);
    try {
      await authApi.resendVerification(email.trim());
      setNotice(t.resendDone);
    } catch (err) {
      setError(errorText(err));
    }
  }

  return (
    <AuthCard icon={<LogIn size={22} />} title={strings.loginHeading} lead={t.loginLead}>
      <form className="stack" onSubmit={(e) => void onSubmit(e)} noValidate>
        <Field
          id="login-email"
          label={strings.emailLabel}
          type="email"
          value={email}
          onChange={setEmail}
          autoComplete="email"
        />
        <PasswordField
          id="login-password"
          label={strings.passwordLabel}
          value={password}
          onChange={setPassword}
          autoComplete="current-password"
        />
        <p className="auth-row">
          <Link to={paths.forgotPassword}>{t.forgotLink}</Link>
        </p>
        {(error || params.get('google') === 'failed') && (
          <p className="field-error" role="alert">
            {error ?? 'Google sign-in could not be completed. Try again or use email.'}
          </p>
        )}
        {needsVerify && (
          <button type="button" className="btn btn--ghost btn--sm" onClick={() => void resend()}>
            {t.resend}
          </button>
        )}
        {notice && (
          <p className="notice-inline" role="status">
            {notice}
          </p>
        )}
        <button type="submit" className="btn btn--primary btn--block" disabled={busy}>
          {strings.loginSubmit}
        </button>
      </form>
      <GoogleSection onError={setError} />
      <p className="auth-switch">
        {strings.noAccount} <Link to={paths.register}>{strings.nav.register}</Link>
      </p>
    </AuthCard>
  );
}

export function RegisterScreen() {
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirm, setConfirm] = useState('');
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [serverError, setServerError] = useState<string | null>(null);
  const [done, setDone] = useState(false);
  const [busy, setBusy] = useState(false);
  const ruleId = useId();
  const config = useQuery({
    queryKey: ['auth-config'],
    queryFn: () => authApi.config(),
    retry: false,
  });

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const next: Record<string, string> = {};
    if (!name.trim()) next.name = t.nameRequired;
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) next.email = t.emailInvalid;
    if (!meetsPolicy(password)) next.password = t.passwordWeak;
    if (password !== confirm) next.confirm = t.passwordsDiffer;
    setErrors(next);
    setServerError(null);
    if (Object.keys(next).length > 0) return;
    setBusy(true);
    try {
      await authApi.register({ full_name: name.trim(), email: email.trim(), password });
      setDone(true);
    } catch (err) {
      setServerError(errorText(err));
    } finally {
      setBusy(false);
    }
  }

  if (done) {
    return (
      <AuthCard icon={<MailCheck size={22} />} title={t.registeredHeading}>
        <p role="status">{t.registered}</p>
        {config.data?.demo_mode && !config.data.email_delivery && (
          <p className="small muted">{t.emailFyp2}</p>
        )}
        <Link className="btn btn--primary btn--block" to={paths.login}>
          {strings.nav.login}
        </Link>
      </AuthCard>
    );
  }

  const errorList = Object.values(errors);
  return (
    <AuthCard icon={<UserPlus size={22} />} title={strings.registerHeading} lead={t.registerLead}>
      <form className="stack" onSubmit={(e) => void onSubmit(e)} noValidate>
        <Field
          id="register-name"
          label={strings.nameLabel}
          value={name}
          onChange={setName}
          autoComplete="name"
          invalid={!!errors.name}
        />
        <Field
          id="register-email"
          label={strings.emailLabel}
          type="email"
          value={email}
          onChange={setEmail}
          autoComplete="email"
          invalid={!!errors.email}
        />
        <PasswordField
          id="register-password"
          label={strings.passwordLabel}
          value={password}
          onChange={setPassword}
          autoComplete="new-password"
          describedBy={ruleId}
          invalid={!!errors.password}
        />
        <p id={ruleId} className="small muted field-hint">
          {t.passwordRule}
        </p>
        <StrengthMeter password={password} />
        <PasswordField
          id="register-confirm"
          label={t.confirmPasswordLabel}
          value={confirm}
          onChange={setConfirm}
          autoComplete="new-password"
          invalid={!!errors.confirm}
        />
        {(errorList.length > 0 || serverError) && (
          <div className="field-error" role="alert">
            {serverError ?? errorList.map((m) => <p key={m}>{m}</p>)}
          </div>
        )}
        <button type="submit" className="btn btn--primary btn--block" disabled={busy}>
          {strings.registerSubmit}
        </button>
      </form>
      <GoogleSection onError={setServerError} />
      <p className="auth-switch">
        {strings.haveAccount} <Link to={paths.login}>{strings.nav.login}</Link>
      </p>
    </AuthCard>
  );
}

export function ForgotPasswordScreen() {
  const [email, setEmail] = useState('');
  const config = useQuery({
    queryKey: ['auth-config'],
    queryFn: () => authApi.config(),
    retry: false,
  });
  const [done, setDone] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    try {
      await authApi.requestReset(email.trim());
      setDone(true);
    } catch (err) {
      setError(errorText(err));
    }
  }

  return (
    <AuthCard icon={<KeyRound size={22} />} title={t.forgotHeading} lead={t.forgotLead}>
      {done ? (
        <>
          <p role="status">{t.forgotDone}</p>
          {config.data?.demo_mode && !config.data.email_delivery && (
            <p className="small muted">{t.emailFyp2}</p>
          )}
        </>
      ) : (
        <form className="stack" onSubmit={(e) => void onSubmit(e)} noValidate>
          <Field
            id="forgot-email"
            label={strings.emailLabel}
            type="email"
            value={email}
            onChange={setEmail}
            autoComplete="email"
          />
          {error && (
            <p className="field-error" role="alert">
              {error}
            </p>
          )}
          <button type="submit" className="btn btn--primary btn--block">
            {t.forgotSubmit}
          </button>
        </form>
      )}
      <p className="auth-switch">
        <Link to={paths.login}>{strings.nav.login}</Link>
      </p>
    </AuthCard>
  );
}

export function ResetPasswordScreen() {
  const [params] = useSearchParams();
  const token = params.get('token') ?? '';
  const [password, setPassword] = useState('');
  const [confirm, setConfirm] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState(false);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!meetsPolicy(password)) return setError(t.passwordWeak);
    if (password !== confirm) return setError(t.passwordsDiffer);
    setError(null);
    try {
      await authApi.confirmReset(token, password);
      setDone(true);
    } catch (err) {
      setError(errorText(err));
    }
  }

  return (
    <AuthCard icon={<KeyRound size={22} />} title={t.resetHeading}>
      {!token ? (
        <p role="alert">{t.resetMissingToken}</p>
      ) : done ? (
        <>
          <p role="status">{t.resetDone}</p>
          <Link className="btn btn--primary btn--block" to={paths.login}>
            {strings.nav.login}
          </Link>
        </>
      ) : (
        <form className="stack" onSubmit={(e) => void onSubmit(e)} noValidate>
          <PasswordField
            id="reset-password"
            label={strings.passwordLabel}
            value={password}
            onChange={setPassword}
            autoComplete="new-password"
          />
          <StrengthMeter password={password} />
          <PasswordField
            id="reset-confirm"
            label={t.confirmPasswordLabel}
            value={confirm}
            onChange={setConfirm}
            autoComplete="new-password"
          />
          {error && (
            <p className="field-error" role="alert">
              {error}
            </p>
          )}
          <button type="submit" className="btn btn--primary btn--block">
            {t.resetSubmit}
          </button>
        </form>
      )}
    </AuthCard>
  );
}

export function VerifyEmailScreen() {
  const [params] = useSearchParams();
  const token = params.get('token') ?? '';
  const verify = useQuery({
    queryKey: ['verify-email', token],
    queryFn: () => authApi.verifyEmail(token),
    enabled: token !== '',
    retry: false,
    staleTime: Infinity,
  });

  return (
    <AuthCard icon={<MailCheck size={22} />} title={t.verifyHeading}>
      {!token || verify.isError ? (
        <p role="alert">{verify.isError ? errorText(verify.error) : t.errors.TOKEN_INVALID}</p>
      ) : verify.isPending ? (
        <p role="status">{t.verifyWorking}</p>
      ) : (
        <>
          <p role="status">{t.verifyDone}</p>
          <Link className="btn btn--primary btn--block" to={paths.login}>
            {strings.nav.login}
          </Link>
        </>
      )}
    </AuthCard>
  );
}
