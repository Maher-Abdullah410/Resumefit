import { Navigate, Route, Routes } from 'react-router-dom'
import ProtectedRoute from './components/ProtectedRoute.jsx'
import Analyze from './pages/Analyze.jsx'
import Billing from './pages/Billing.jsx'
import Builder from './pages/Builder.jsx'
import { CheckoutCancel, CheckoutSuccess, LocalSandboxCheckout } from './pages/CheckoutStatus.jsx'
import Dashboard from './pages/Dashboard.jsx'
import ForgotPassword from './pages/ForgotPassword.jsx'
import Home from './pages/Home.jsx'
import { ContactPage, InfoPage } from './pages/InfoPages.jsx'
import Login from './pages/Login.jsx'
import Pricing from './pages/Pricing.jsx'
import ResetPassword from './pages/ResetPassword.jsx'
import Results from './pages/Results.jsx'
import Rewrite from './pages/Rewrite.jsx'
import Settings from './pages/Settings.jsx'
import Signup from './pages/Signup.jsx'
import AdminAnalytics from './pages/admin/AdminAnalytics.jsx'
import AdminAuditLog from './pages/admin/AdminAuditLog.jsx'
import AdminDashboard from './pages/admin/AdminDashboard.jsx'
import AdminPayments from './pages/admin/AdminPayments.jsx'
import AdminReviewDetail from './pages/admin/AdminReviewDetail.jsx'
import AdminReviews from './pages/admin/AdminReviews.jsx'
import AdminUsers from './pages/admin/AdminUsers.jsx'

export default function App() {
  return (
    <Routes>
      {/* Public */}
      <Route path="/" element={<Home />} />
      <Route path="/pricing" element={<Pricing />} />
      <Route path="/about" element={<InfoPage page="about" />} />
      <Route path="/contact" element={<ContactPage />} />
      <Route path="/privacy" element={<InfoPage page="privacy" />} />
      <Route path="/terms" element={<InfoPage page="terms" />} />

      {/* Auth */}
      <Route path="/login" element={<Login />} />
      <Route path="/signup" element={<Signup />} />
      <Route path="/forgot-password" element={<ForgotPassword />} />
      <Route path="/reset-password" element={<ResetPassword />} />

      {/* User App */}
      <Route path="/dashboard" element={<ProtectedRoute><Dashboard /></ProtectedRoute>} />
      <Route path="/analyze" element={<ProtectedRoute><Analyze /></ProtectedRoute>} />
      <Route path="/analyses/:analysisId" element={<ProtectedRoute><Results /></ProtectedRoute>} />
      <Route path="/analyses/:analysisId/rewrite" element={<ProtectedRoute><Rewrite /></ProtectedRoute>} />
      <Route path="/builder" element={<ProtectedRoute><Builder /></ProtectedRoute>} />
      <Route path="/builder/:resumeId" element={<ProtectedRoute><Builder /></ProtectedRoute>} />
      <Route path="/billing" element={<ProtectedRoute><Billing /></ProtectedRoute>} />
      <Route path="/checkout/success" element={<ProtectedRoute><CheckoutSuccess /></ProtectedRoute>} />
      <Route path="/checkout/cancel" element={<ProtectedRoute><CheckoutCancel /></ProtectedRoute>} />
      <Route path="/checkout/local-sandbox" element={<ProtectedRoute><LocalSandboxCheckout /></ProtectedRoute>} />
      <Route path="/settings" element={<ProtectedRoute><Settings /></ProtectedRoute>} />

      {/* Protected Admin Area */}
      <Route path="/admin" element={<ProtectedRoute adminOnly><AdminDashboard /></ProtectedRoute>} />
      <Route path="/admin/reviews" element={<ProtectedRoute adminOnly><AdminReviews /></ProtectedRoute>} />
      <Route path="/admin/reviews/:analysisId" element={<ProtectedRoute adminOnly><AdminReviewDetail /></ProtectedRoute>} />
      <Route path="/admin/users" element={<ProtectedRoute adminOnly><AdminUsers /></ProtectedRoute>} />
      <Route path="/admin/payments" element={<ProtectedRoute adminOnly><AdminPayments /></ProtectedRoute>} />
      <Route path="/admin/analytics" element={<ProtectedRoute adminOnly><AdminAnalytics /></ProtectedRoute>} />
      <Route path="/admin/audit-logs" element={<ProtectedRoute adminOnly><AdminAuditLog /></ProtectedRoute>} />

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
