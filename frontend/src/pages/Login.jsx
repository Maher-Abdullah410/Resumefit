import { useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { PageLayout } from '../components/SiteLayout.jsx'
import { useAuth } from '../context/AuthContext.jsx'

export default function Login() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [totpCode, setTotpCode] = useState('')
  const [needsTotp, setNeedsTotp] = useState(false)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const submit = async (e) => {
    e.preventDefault()
    setError('')
    setBusy(true)
    try {
      const data = await login(email, password, needsTotp ? totpCode : null)
      const fallback = data?.user?.role === 'admin' ? '/admin' : '/dashboard'
      const next = location.state?.from?.pathname || fallback
      navigate(next, { replace: true })
    } catch (err) {
      if (err.code === 'TOTP_REQUIRED') {
        setNeedsTotp(true)
        setError('Enter the 6-digit code from your authenticator app.')
      } else {
        setError(err.message)
      }
    } finally {
      setBusy(false)
    }
  }

  return (
    <PageLayout>
      <div className="mx-auto max-w-md px-4 py-14 sm:px-6">
        <div className="rf-card p-6 sm:p-8">
          <h1 className="text-2xl font-black text-slate-900 dark:text-white">Welcome back</h1>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Sign in to access your ATS analyses and Resume Builder drafts.
          </p>

          {error && (
            <p role="alert" className="mt-4 rounded-xl bg-rose-50 px-4 py-3 text-sm text-rose-700 dark:bg-rose-950/60 dark:text-rose-300">
              {error}
            </p>
          )}

          <form onSubmit={submit} className="mt-6 space-y-4">
            <div>
              <label htmlFor="login-email" className="mb-1 block text-sm font-medium">Email</label>
              <input
                id="login-email"
                type="email"
                required
                className="rf-input"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
              />
            </div>
            <div>
              <div className="mb-1 flex items-center justify-between">
                <label htmlFor="login-password" className="text-sm font-medium">Password</label>
                <Link to="/forgot-password" className="text-xs font-semibold text-indigo-600 hover:underline dark:text-indigo-400">
                  Forgot password?
                </Link>
              </div>
              <input
                id="login-password"
                type="password"
                required
                className="rf-input"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
            </div>
            {needsTotp && (
              <div>
                <label htmlFor="login-totp" className="mb-1 block text-sm font-medium">2FA Authenticator Code</label>
                <input
                  id="login-totp"
                  type="text"
                  inputMode="numeric"
                  required
                  maxLength={6}
                  className="rf-input tracking-widest"
                  value={totpCode}
                  onChange={(e) => setTotpCode(e.target.value)}
                  placeholder="123456"
                />
              </div>
            )}
            <button type="submit" disabled={busy} className="rf-btn-primary w-full py-3">
              {busy ? 'Signing in…' : 'Log in'}
            </button>
          </form>

          <p className="mt-6 text-center text-sm text-slate-600 dark:text-slate-400">
            New to ResumeFit?{' '}
            <Link to="/signup" className="font-semibold text-indigo-600 hover:underline dark:text-indigo-400">
              Create a free account
            </Link>
          </p>
        </div>
      </div>
    </PageLayout>
  )
}
