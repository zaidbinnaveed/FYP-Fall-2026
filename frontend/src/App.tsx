import { useQuery } from '@tanstack/react-query';
import { request } from './api/http';
import { lazy, Suspense } from 'react';
import { Link, Navigate, Route, Routes } from 'react-router';
import { AssistantProvider } from './assistant/AssistantProvider';
import { AssistantWidget } from './assistant/AssistantWidget';
import { useAuth } from './auth/context';
import { upcoming } from './features';
import { ContactPage, PolicyPage, UpcomingPage } from './screens/ServicePages';
import { AuthProvider } from './auth/AuthProvider';
import { Layout } from './components/Layout';
import { ToastProvider } from './components/Toast';
import { mockupMode } from './mockupMode';
import { paths } from './navigation';
import { AdminScreen } from './screens/AdminScreen';
import {
  ForgotPasswordScreen,
  LoginScreen,
  RegisterScreen,
  ResetPasswordScreen,
  VerifyEmailScreen,
} from './screens/AuthScreens';
import { CompareScreen } from './screens/CompareScreen';
import { NotFoundScreen } from './screens/NotFoundScreen';
import { HospitalsScreen } from './screens/HospitalsScreen';
import { ModelPage } from './screens/ModelPage';

const LandingPage = lazy(() =>
  import('./landing/LandingPage').then((m) => ({ default: m.LandingPage })),
);

function PreviewAccount({ title }: { title: string }) {
  return (
    <section className="card auth-card">
      <h1>{title}</h1>
      <p>Email registration and Google sign-in will open when account services launch in FYP II.</p>
      <div className="product-links">
        <Link className="btn btn--primary" to={paths.screening}>
          Explore Sample Screening
        </Link>
        <Link to={paths.contact}>Contact Us</Link>
      </div>
    </section>
  );
}

function ProtectedAdmin() {
  const { ready, user } = useAuth();
  const access = useQuery({
    queryKey: ['admin-access', user?.user_id],
    queryFn: () => request<{ authorized: boolean }>('/users/admin-access'),
    enabled: ready && user?.role === 'admin',
    retry: false,
    staleTime: 0,
  });
  if (!ready || (user?.role === 'admin' && access.isPending))
    return <p role="status">Checking your session...</p>;
  if (!user) return <Navigate to={paths.login} replace />;
  return user.role === 'admin' && access.data?.authorized ? <AdminScreen /> : <NotFoundScreen />;
}

export function App() {
  return (
    <AuthProvider>
      <ToastProvider>
        <AssistantProvider>
          {mockupMode && (
            <p className="preview-mode" role="note">
              Public preview. Explore research, find care, and try sample screening results.
            </p>
          )}
          <Routes>
            <Route
              path={paths.home}
              element={
                <Suspense fallback={<div className="landing-loading" aria-busy="true" />}>
                  <LandingPage />
                </Suspense>
              }
            />
            <Route path={paths.screening} element={<ModelPage />} />
            <Route element={<Layout />}>
              <Route
                path={paths.login}
                element={mockupMode ? <PreviewAccount title="Sign In" /> : <LoginScreen />}
              />
              <Route
                path={paths.register}
                element={mockupMode ? <PreviewAccount title="Sign Up" /> : <RegisterScreen />}
              />
              <Route
                path={paths.forgotPassword}
                element={
                  mockupMode ? <PreviewAccount title="Forgot Password" /> : <ForgotPasswordScreen />
                }
              />
              <Route
                path={paths.resetPassword}
                element={
                  mockupMode ? <PreviewAccount title="Reset Password" /> : <ResetPasswordScreen />
                }
              />
              <Route
                path={paths.verifyEmail}
                element={
                  mockupMode ? <PreviewAccount title="Verify Email" /> : <VerifyEmailScreen />
                }
              />
              <Route path={paths.research} element={<CompareScreen />} />
              <Route path={paths.compare} element={<Navigate to={paths.research} replace />} />
              <Route path={paths.upload} element={<Navigate to={paths.screening} replace />} />
              <Route path="/result/*" element={<Navigate to={paths.screening} replace />} />
              <Route path={paths.hospitals} element={<HospitalsScreen />} />
              <Route path={paths.contact} element={<ContactPage />} />
              <Route path={paths.support} element={<Navigate to={paths.contact} replace />} />
              <Route path={paths.privacy} element={<PolicyPage privacy />} />
              <Route path={paths.terms} element={<PolicyPage />} />
              <Route path={paths.admin} element={<ProtectedAdmin />} />
              <Route path={paths.fyp2} element={<UpcomingPage />} />
              {upcoming.map((feature) => (
                <Route
                  key={feature.path}
                  path={feature.path}
                  element={<UpcomingPage feature={feature} />}
                />
              ))}
              <Route path="*" element={<NotFoundScreen />} />
            </Route>
          </Routes>
          <AssistantWidget />
        </AssistantProvider>
      </ToastProvider>
    </AuthProvider>
  );
}
