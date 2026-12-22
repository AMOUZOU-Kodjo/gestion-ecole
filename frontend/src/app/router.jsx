import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AppShell } from '../components/layout/AppShell.jsx'
import { PERMISSIONS } from '../lib/permissions.js'
import { ProtectedRoute } from './ProtectedRoute.jsx'
import { RoleHome } from './RoleHome.jsx'
import { LoginPage } from '../features/auth/pages/LoginPage.jsx'
import { ResetPasswordPage } from '../features/auth/pages/ResetPasswordPage.jsx'
import { AccessDeniedPage } from '../features/auth/pages/AccessDeniedPage.jsx'
import { ProfilePage } from '../features/auth/pages/ProfilePage.jsx'
import { LandingPage } from '../features/public/pages/LandingPage.jsx'
import { LegalPage } from '../features/legal/pages/LegalPage.jsx'
import { DemoSignupPage } from '../features/public/pages/DemoSignupPage.jsx'
import { DemoInstantPage } from '../features/public/pages/DemoInstantPage.jsx'
import { StudentsPage } from '../features/students/pages/StudentsPage.jsx'
import { StudentDetailPage } from '../features/students/pages/StudentDetailPage.jsx'
import { FeesPage } from '../features/fees/pages/FeesPage.jsx'
import { CollectPage } from '../features/payments/pages/CollectPage.jsx'
import { ReceiptsPage } from '../features/payments/pages/ReceiptsPage.jsx'
import { CashPage } from '../features/payments/pages/CashPage.jsx'
import { OverduePage } from '../features/followup/pages/OverduePage.jsx'
import { ReportsPage } from '../features/dashboard/pages/ReportsPage.jsx'
import { GradesPage } from '../features/grades/pages/GradesPage.jsx'
import { MessagesPage } from '../features/messages/pages/MessagesPage.jsx'
import { TeacherManagementPage } from '../features/teachers/pages/TeacherManagementPage.jsx'
import { SettingsPage } from '../features/settings/pages/SettingsPage.jsx'
import { SchoolsPage } from '../features/schools/pages/SchoolsPage.jsx'
import { DesignPage } from '../pages/DesignPage.jsx'

export function AppRouter() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<LandingPage />} />
        <Route path="/demo" element={<DemoInstantPage />} />
        <Route path="/inscription-demo" element={<DemoSignupPage />} />
        <Route path="/connexion" element={<LoginPage />} />
        <Route path="/reinitialisation" element={<ResetPasswordPage />} />
        <Route path="/mentions-legales" element={<LegalPage page="mentions-legales" />} />
        <Route path="/confidentialite" element={<LegalPage page="confidentialite" />} />
        <Route path="/cgu" element={<LegalPage page="cgu" />} />
        <Route path="/cookies" element={<LegalPage page="cookies" />} />
        <Route path="/design" element={import.meta.env.DEV ? <DesignPage /> : <Navigate to="/" replace />} />

        <Route element={<ProtectedRoute />}>
          <Route element={<AppShell />}>
            <Route path="tableau-de-bord" element={<RoleHome />} />

            <Route element={<ProtectedRoute roles={PERMISSIONS.manageStudents} />}>
              <Route path="eleves" element={<StudentsPage />} />
              <Route path="eleves/:studentId" element={<StudentDetailPage />} />
            </Route>

            <Route element={<ProtectedRoute roles={PERMISSIONS.manageFees} />}>
              <Route path="frais" element={<FeesPage />} />
            </Route>

            <Route element={<ProtectedRoute roles={PERMISSIONS.collect} />}>
              <Route path="encaisser" element={<CollectPage />} />
              <Route path="recus" element={<ReceiptsPage />} />
              <Route path="caisse" element={<CashPage />} />
            </Route>

            <Route element={<ProtectedRoute roles={['director', 'secretary', 'teacher']} />}>
              <Route path="notes" element={<GradesPage />} />
            </Route>

            <Route element={<ProtectedRoute roles={['director', 'accountant', 'secretary']} />}>
              <Route path="messages" element={<MessagesPage />} />
            </Route>

            <Route element={<ProtectedRoute roles={['director', 'accountant']} />}>
              <Route path="enseignants" element={<TeacherManagementPage />} />
            </Route>

            <Route element={<ProtectedRoute roles={PERMISSIONS.readFollowup} />}>
              <Route path="impayes" element={<OverduePage />} />
              <Route path="rapports" element={<ReportsPage />} />
            </Route>

            <Route element={<ProtectedRoute roles={PERMISSIONS.manageSettings} />}>
              <Route path="parametres" element={<SettingsPage />} />
            </Route>

            <Route element={<ProtectedRoute roles={['super_admin']} />}>
              <Route path="ecoles" element={<SchoolsPage />} />
            </Route>

            <Route path="profil" element={<ProfilePage />} />
            <Route path="acces-refuse" element={<AccessDeniedPage />} />
          </Route>
        </Route>

        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  )
}
