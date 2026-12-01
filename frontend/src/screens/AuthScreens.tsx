import { LogIn, UserPlus } from 'lucide-react';
import { useState, type FormEvent } from 'react';
import { Link, useNavigate } from 'react-router';
import { api } from '../api';
import { useDemoAuth } from '../auth/context';
import { paths } from '../navigation';
import { strings } from '../strings';

function Field({
  id,
  label,
  type,
  value,
  onChange,
}: {
  id: string;
  label: string;
  type: string;
  value: string;
  onChange: (v: string) => void;
}) {
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      <input
        id={id}
        className="input"
        type={type}
        autoComplete="off"
        value={value}
        onChange={(e) => onChange(e.target.value)}
      />
    </div>
  );
}

/** UC-USR-02 (mock): any input is accepted. */
export function LoginScreen() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const { signIn } = useDemoAuth();
  const navigate = useNavigate();

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    signIn(await api.login(email, password));
    await navigate(paths.upload);
  }

  return (
    <section className="card auth-card">
      <title>{`${strings.loginHeading} — ${strings.appName}`}</title>
      <span className="auth-icon" aria-hidden="true">
        <LogIn size={22} />
      </span>
      <h1>{strings.loginHeading}</h1>
      <p className="muted">{strings.authDemoNote}</p>
      <form className="stack" onSubmit={(e) => void onSubmit(e)}>
        <Field
          id="login-email"
          label={strings.emailLabel}
          type="email"
          value={email}
          onChange={setEmail}
        />
        <Field
          id="login-password"
          label={strings.passwordLabel}
          type="password"
          value={password}
          onChange={setPassword}
        />
        <button type="submit" className="btn btn--primary btn--block">
          {strings.loginSubmit}
        </button>
      </form>
      <p className="auth-switch">
        {strings.noAccount} <Link to={paths.register}>{strings.nav.register}</Link>
      </p>
    </section>
  );
}

/** UC-USR-01 (mock): any input is accepted. */
export function RegisterScreen() {
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const { signIn } = useDemoAuth();
  const navigate = useNavigate();

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    signIn(await api.register(name, email, password));
    await navigate(paths.upload);
  }

  return (
    <section className="card auth-card">
      <title>{`${strings.registerHeading} — ${strings.appName}`}</title>
      <span className="auth-icon" aria-hidden="true">
        <UserPlus size={22} />
      </span>
      <h1>{strings.registerHeading}</h1>
      <p className="muted">{strings.authDemoNote}</p>
      <form className="stack" onSubmit={(e) => void onSubmit(e)}>
        <Field
          id="register-name"
          label={strings.nameLabel}
          type="text"
          value={name}
          onChange={setName}
        />
        <Field
          id="register-email"
          label={strings.emailLabel}
          type="email"
          value={email}
          onChange={setEmail}
        />
        <Field
          id="register-password"
          label={strings.passwordLabel}
          type="password"
          value={password}
          onChange={setPassword}
        />
        <button type="submit" className="btn btn--primary btn--block">
          {strings.registerSubmit}
        </button>
      </form>
      <p className="auth-switch">
        {strings.haveAccount} <Link to={paths.login}>{strings.nav.login}</Link>
      </p>
    </section>
  );
}
