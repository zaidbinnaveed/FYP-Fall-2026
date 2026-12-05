import { lazy, Suspense } from 'react';
import { Navigate, Route, Routes } from 'react-router';
import { AssistantProvider } from './assistant/AssistantProvider';
import { AssistantWidget } from './assistant/AssistantWidget';
import { AuthProvider } from './auth/AuthProvider';
import { Layout } from './components/Layout';
import { ToastProvider } from './components/Toast';
import { mockupMode } from './mockupMode';
import { AppointmentsPage, Fyp2Hub, PrescriptionsPage, RemindersCalendarPage } from './fyp2';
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
import { SupportScreen } from './screens/SupportScreen';
import { TreatmentScreen } from './screens/TreatmentScreen';

const LandingPage = lazy(() =>
  import('./landing/LandingPage').then((m) => ({ default: m.LandingPage })),
);

const mockupAccountNotice = <p>Accounts are only available in the local research app.</p>;

export function App() {
  return (
    <AuthProvider>
      <ToastProvider>
        <AssistantProvider>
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
                element={mockupMode ? mockupAccountNotice : <LoginScreen />}
              />
              <Route
                path={paths.register}
                element={mockupMode ? mockupAccountNotice : <RegisterScreen />}
              />
              <Route
                path={paths.forgotPassword}
                element={mockupMode ? mockupAccountNotice : <ForgotPasswordScreen />}
              />
              <Route
                path={paths.resetPassword}
                element={mockupMode ? mockupAccountNotice : <ResetPasswordScreen />}
              />
              <Route
                path={paths.verifyEmail}
                element={mockupMode ? mockupAccountNotice : <VerifyEmailScreen />}
              />
              <Route path={paths.research} element={<CompareScreen />} />
              <Route path={paths.compare} element={<Navigate to={paths.research} replace />} />
              <Route path={paths.upload} element={<Navigate to={paths.screening} replace />} />
              <Route path="/result/*" element={<Navigate to={paths.screening} replace />} />
              <Route path={paths.hospitals} element={<HospitalsScreen />} />
              <Route path={paths.treatment} element={<TreatmentScreen />} />
              <Route path={paths.support} element={<SupportScreen />} />
              <Route path={paths.admin} element={<AdminScreen />} />
              <Route path={paths.fyp2} element={<Fyp2Hub />} />
              <Route path={paths.fyp2Appointments} element={<AppointmentsPage />} />
              <Route path={paths.fyp2Prescriptions} element={<PrescriptionsPage />} />
              <Route path={paths.fyp2Reminders} element={<RemindersCalendarPage />} />
              <Route path="*" element={<NotFoundScreen />} />
            </Route>
          </Routes>
          <AssistantWidget />
        </AssistantProvider>
      </ToastProvider>
    </AuthProvider>
  );
}
