import React from 'react';
import { BrowserRouter, Routes, Route, Navigate, useParams } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';

// Layouts
import { CustomerLayout } from './layouts/CustomerLayout';
import { EmployeeLayout } from './layouts/EmployeeLayout';

// Auth Pages
import { Login } from './pages/Login';
import { Register } from './pages/Register';

// Customer Portal Pages
import { CustomerDashboard } from './pages/customer/CustomerDashboard';
import { CustomerSubmitClaim } from './pages/customer/CustomerSubmitClaim';
import { CustomerClaimsList } from './pages/customer/CustomerClaimsList';
import { CustomerClaimDetails } from './pages/customer/CustomerClaimDetails';
import { CustomerProfile } from './pages/customer/CustomerProfile';

// Employee Portal Pages
import { EmployeeDashboard } from './pages/employee/EmployeeDashboard';
import { EmployeeClaimsManagement } from './pages/employee/EmployeeClaimsManagement';
import { EmployeeClaimDetails } from './pages/employee/EmployeeClaimDetails';
import { EmployeeInvestigation } from './pages/employee/EmployeeInvestigation';
import { EmployeeReviewAudit } from './pages/employee/EmployeeReviewAudit';

// Root Route Gateway: Auto-routes user to their portal
const RootRedirect: React.FC = () => {
  const { user, isAuthenticated, isLoading } = useAuth();

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-navy-950 text-white font-mono text-xs">
        Initializing ClaimGuard Security Context...
      </div>
    );
  }

  if (!isAuthenticated || !user) {
    return <Navigate to="/login" replace />;
  }

  if (user.role === 'customer') {
    return <Navigate to="/customer/dashboard" replace />;
  }

  return <Navigate to="/employee/dashboard" replace />;
};

// Customer Route Protection
const CustomerRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, isAuthenticated, isLoading } = useAuth();

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-50 text-slate-500 font-sans text-xs">
        Validating Policyholder Access...
      </div>
    );
  }

  if (!isAuthenticated || !user) {
    return <Navigate to="/login" replace />;
  }

  if (user.role !== 'customer') {
    return <Navigate to="/employee/dashboard" replace />;
  }

  return <>{children}</>;
};

// Employee Route Protection
const EmployeeRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, isAuthenticated, isLoading } = useAuth();

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-navy-950 text-white font-mono text-xs">
        Verifying Internal Security Clearance...
      </div>
    );
  }

  if (!isAuthenticated || !user) {
    return <Navigate to="/login" replace />;
  }

  if (user.role === 'customer') {
    return <Navigate to="/customer/dashboard" replace />;
  }

  return <>{children}</>;
};

// Backward Compatibility Handlers
const LegacyClaimRedirect: React.FC = () => {
  const { user } = useAuth();
  const { id } = useParams<{ id: string }>();
  if (user?.role === 'customer') {
    return <Navigate to={`/customer/claims/${id}`} replace />;
  }
  return <Navigate to={`/employee/claims/${id}`} replace />;
};

const LegacyInvestigationRedirect: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  return <Navigate to={`/employee/investigation?claimId=${id}`} replace />;
};

const LegacyReviewRedirect: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  return <Navigate to={`/employee/review-audit?claimId=${id}`} replace />;
};

export const App: React.FC = () => {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          {/* Public Authentication */}
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />

          {/* Root Gateway */}
          <Route path="/" element={<RootRedirect />} />

          {/* 1. CUSTOMER PORTAL (Policyholders) */}
          <Route
            path="/customer"
            element={
              <CustomerRoute>
                <CustomerLayout />
              </CustomerRoute>
            }
          >
            <Route index element={<Navigate to="/customer/dashboard" replace />} />
            <Route path="dashboard" element={<CustomerDashboard />} />
            <Route path="submit" element={<CustomerSubmitClaim />} />
            <Route path="claims" element={<CustomerClaimsList />} />
            <Route path="claims/:id" element={<CustomerClaimDetails />} />
            <Route path="profile" element={<CustomerProfile />} />
          </Route>

          {/* 2. INSURANCE EMPLOYEE PORTAL (Officers, SIU, Admins) */}
          <Route
            path="/employee"
            element={
              <EmployeeRoute>
                <EmployeeLayout />
              </EmployeeRoute>
            }
          >
            <Route index element={<Navigate to="/employee/dashboard" replace />} />
            <Route path="dashboard" element={<EmployeeDashboard />} />
            <Route path="claims" element={<EmployeeClaimsManagement />} />
            <Route path="claims/:id" element={<EmployeeClaimDetails />} />
            <Route path="investigation" element={<EmployeeInvestigation />} />
            <Route path="review-audit" element={<EmployeeReviewAudit />} />
          </Route>

          {/* Legacy Route Fallbacks */}
          <Route path="/submit" element={<Navigate to="/customer/submit" replace />} />
          <Route path="/claims" element={<Navigate to="/" replace />} />
          <Route path="/claims/:id" element={<LegacyClaimRedirect />} />
          <Route path="/claims/:id/investigation" element={<LegacyInvestigationRedirect />} />
          <Route path="/claims/:id/review" element={<LegacyReviewRedirect />} />
          <Route path="/claims/:id/audit" element={<LegacyReviewRedirect />} />

          {/* Catch-all */}
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
};

export default App;
