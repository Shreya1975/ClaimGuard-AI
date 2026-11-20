import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import { DashboardLayout } from './layouts/DashboardLayout';
import { Login } from './pages/Login';
import { Register } from './pages/Register';
import { Dashboard } from './pages/Dashboard';
import { SubmitClaim } from './pages/SubmitClaim';
import { ClaimsList } from './pages/ClaimsList';
import { ClaimDetails } from './pages/ClaimDetails';
import { InvestigationDashboard } from './pages/InvestigationDashboard';
import { RiskAssessmentView } from './pages/RiskAssessmentView';
import { HumanReview } from './pages/HumanReview';
import { AuditHistory } from './pages/AuditHistory';

const ProtectedRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { isAuthenticated, isLoading } = useAuth();

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-navy-950 text-white font-mono text-sm">
        Initializing ClaimGuard Security Context...
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  return <>{children}</>;
};

export const App: React.FC = () => {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          {/* Public Authentication */}
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />

          {/* Protected Application Routes */}
          <Route
            path="/"
            element={
              <ProtectedRoute>
                <DashboardLayout />
              </ProtectedRoute>
            }
          >
            <Route index element={<Dashboard />} />
            <Route path="submit" element={<SubmitClaim />} />
            <Route path="claims" element={<ClaimsList />} />
            <Route path="claims/:id" element={<ClaimDetails />} />
            <Route path="claims/:id/investigation" element={<InvestigationDashboard />} />
            <Route path="claims/:id/risk" element={<RiskAssessmentView />} />
            <Route path="claims/:id/review" element={<HumanReview />} />
            <Route path="claims/:id/audit" element={<AuditHistory />} />
          </Route>

          {/* Catch-all redirect */}
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
};

export default App;
