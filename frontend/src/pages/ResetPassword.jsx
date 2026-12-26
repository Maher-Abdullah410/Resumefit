import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { PageLayout } from '../components/SiteLayout.jsx'
import { api } from '../services/api.js'

export default function ResetPassword() {
  const [params] = useSearchParams()
  const [token, setToken] = useState(params.get('token') || '')
  const [password, setPassword] = useState('')
  const [done, setDone] = useState(false)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const submit = async (e) => {
    e.preventDefault()
    setError('')
    setBusy(true)
    try {
      await api.resetPassword(token, password)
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
          <h1 className="text-2xl font-black text-slate-900 dark:text-white">Choose a new password</h1>
          {error && <p className="mt-4 rounded-xl bg-rose-50 px-4 py-3 text-sm text-rose-700">{error}</p>}
          {done ? (
            <div className="mt-6 space-y-4">
              <p className="rounded-xl bg-emerald-50 p-4 text-sm text-emerald-800 dark:bg-emerald-950/50 dark:text-emerald-300">
                Your password has been updated.
              </p>
              <Link to="/login" className="rf-btn-primary w-full py-3">
                Sign in now
              </Link>
            </div>
          ) : (
            <form onSubmit={submit} className="mt-6 space-y-4">
              <div>
                <label className="mb-1 block text-sm font-medium">Reset Token</label>
                <input required className="rf-input" value={token} onChange={(e) => setToken(e.target.value)} />
              </div>
              <div>
                <label className="mb-1 block text-sm font-medium">New Password</label>
                <input
                  type="password"
                  required
                  className="rf-input"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="At least 8 chars with letters & digits"
                />
              </div>
              <button type="submit" disabled={busy} className="rf-btn-primary w-full py-3">
                {busy ? 'Updating…' : 'Reset password'}
              </button>
            </form>
          )}
        </div>
      </div>
    </PageLayout>
  )
}
