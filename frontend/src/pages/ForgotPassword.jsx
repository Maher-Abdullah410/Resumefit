import { useState } from 'react'
import { Link } from 'react-router-dom'
import { PageLayout } from '../components/SiteLayout.jsx'
import { api } from '../services/api.js'

export default function ForgotPassword() {
  const [email, setEmail] = useState('')
  const [done, setDone] = useState(false)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const submit = async (e) => {
    e.preventDefault()
    setError('')
    setBusy(true)
    try {
      await api.forgotPassword(email)
      setDone(true)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <PageLayout>
      <div className="mx-auto max-w-md px-4 py-14">
        <div className="rf-card p-8">
          <h1 className="text-2xl font-black text-slate-900 dark:text-white">Reset your password</h1>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Enter your account email and we will send a password reset link.
          </p>
          {error && <p className="mt-4 rounded-xl bg-rose-50 px-4 py-3 text-sm text-rose-700">{error}</p>}
          {done ? (
            <div className="mt-6 rounded-xl bg-emerald-50 p-4 text-sm text-emerald-800 dark:bg-emerald-950/50 dark:text-emerald-300">
              If an account with that email exists, a reset link has been sent (check backend console logs in dev mode).
            </div>
          ) : (
            <form onSubmit={submit} className="mt-6 space-y-4">
              <div>
                <label className="mb-1 block text-sm font-medium">Email</label>
                <input type="email" required className="rf-input" value={email} onChange={(e) => setEmail(e.target.value)} />
              </div>
              <button type="submit" disabled={busy} className="rf-btn-primary w-full py-3">
                {busy ? 'Sending…' : 'Send reset link'}
              </button>
            </form>
          )}
          <p className="mt-6 text-center text-sm">
            <Link to="/login" className="font-semibold text-indigo-600 hover:underline dark:text-indigo-400">
              Back to login
            </Link>
          </p>
        </div>
      </div>
    </PageLayout>
  )
}
