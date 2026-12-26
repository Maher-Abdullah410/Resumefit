import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { PageLayout } from '../components/SiteLayout.jsx'
import { useAuth } from '../context/AuthContext.jsx'
import { api } from '../services/api.js'

export default function Signup() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const [fullName, setFullName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [consent, setConsent] = useState(false)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const submit = async (e) => {
    e.preventDefault()
    setError('')
    setBusy(true)
    try {
      await api.register({ full_name: fullName, email, password, consent })
      await login(email, password)
      navigate('/dashboard', { replace: true })
    } catch (err) {
      const detail = err.details?.[0]?.issue
      setError(detail ? `${err.message} (${detail})` : err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <PageLayout>
      <div className="mx-auto max-w-md px-4 py-12 sm:px-6">
        <div className="rf-card p-6 sm:p-8">
          <h1 className="text-2xl font-black text-slate-900 dark:text-white">Create your account</h1>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Start with 3 free ATS analyses per month and the Beginner Resume Builder.
          </p>

          {error && (
            <p role="alert" className="mt-4 rounded-xl bg-rose-50 px-4 py-3 text-sm text-rose-700 dark:bg-rose-950/60 dark:text-rose-300">
              {error}
            </p>
          )}

          <form onSubmit={submit} className="mt-6 space-y-4">
            <div>
              <label htmlFor="signup-name" className="mb-1 block text-sm font-medium">Full name</label>
              <input
                id="signup-name"
                required
                className="rf-input"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                placeholder="Maher Abdullah"
              />
            </div>
            <div>
              <label htmlFor="signup-email" className="mb-1 block text-sm font-medium">Email</label>
              <input
                id="signup-email"
                type="email"
                required
                className="rf-input"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
              />
            </div>
            <div>
              <label htmlFor="signup-password" className="mb-1 block text-sm font-medium">Password</label>
              <input
                id="signup-password"
                type="password"
                required
                className="rf-input"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="At least 8 characters with letters & digits"
              />
            </div>

            <label className="flex items-start gap-2.5 rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs leading-5 text-slate-600 dark:border-slate-800 dark:bg-slate-950 dark:text-slate-300">
              <input
                type="checkbox"
                required
                checked={consent}
                onChange={(e) => setConsent(e.target.checked)}
                className="mt-0.5 size-4 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
              />
              <span>
                I consent to ResumeFit processing and encrypting (AES-256) my resume data. I understand that ATS scores are estimates and that resumes may be reviewed in limited masked/audited cases for quality and support.{' '}
                <Link to="/privacy" className="font-semibold text-indigo-600 underline dark:text-indigo-400">
                  Privacy Policy
                </Link>
              </span>
            </label>

            <button type="submit" disabled={busy} className="rf-btn-primary w-full py-3">
              {busy ? 'Creating account…' : 'Create free account'}
            </button>
          </form>

          <p className="mt-6 text-center text-sm text-slate-600 dark:text-slate-400">
            Already have an account?{' '}
            <Link to="/login" className="font-semibold text-indigo-600 hover:underline dark:text-indigo-400">
              Log in
            </Link>
          </p>
        </div>
      </div>
    </PageLayout>
  )
}
