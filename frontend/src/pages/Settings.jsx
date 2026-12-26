import { ShieldCheck, Trash2 } from 'lucide-react'
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { PageLayout } from '../components/SiteLayout.jsx'
import { useAuth } from '../context/AuthContext.jsx'
import { api } from '../services/api.js'

export default function Settings() {
  const { user, refreshUser, logout } = useAuth()
  const navigate = useNavigate()
  const [fullName, setFullName] = useState(user?.full_name || '')
  const [currentPassword, setCurrentPassword] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [deletePassword, setDeletePassword] = useState('')
  const [totpSetup, setTotpSetup] = useState(null)
  const [totpCode, setTotpCode] = useState('')
  const [msg, setMsg] = useState('')
  const [error, setError] = useState('')

  const saveProfile = async (e) => {
    e.preventDefault()
    setError('')
    setMsg('')
    try {
      await api.updateProfile(fullName)
      await refreshUser()
      setMsg('Profile updated.')
    } catch (err) {
      setError(err.message)
    }
  }

  const changePwd = async (e) => {
    e.preventDefault()
    setError('')
    setMsg('')
    try {
      const res = await api.changePassword(currentPassword, newPassword)
      setCurrentPassword('')
      setNewPassword('')
      setMsg(res.message)
    } catch (err) {
      setError(err.message)
    }
  }

  const start2fa = async () => {
    setError('')
    try {
      const res = await api.setup2fa()
      setTotpSetup(res)
    } catch (err) {
      setError(err.message)
    }
  }

  const verify2fa = async (e) => {
    e.preventDefault()
    setError('')
    try {
      await api.verify2fa(totpCode)
      await refreshUser()
      setTotpSetup(null)
      setTotpCode('')
      setMsg('Two-factor authentication enabled.')
    } catch (err) {
      setError(err.message)
    }
  }

  const disable2fa = async (e) => {
    e.preventDefault()
    setError('')
    try {
      await api.disable2fa(totpCode)
      await refreshUser()
      setTotpCode('')
      setMsg('Two-factor authentication disabled.')
    } catch (err) {
      setError(err.message)
    }
  }

  const deleteAccount = async (e) => {
    e.preventDefault()
    if (!window.confirm('Permanently delete your account, resumes, photos, and analyses?')) return
    setError('')
    try {
      await api.deleteAccount(deletePassword)
      await logout()
      navigate('/', { replace: true })
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <PageLayout>
      <div className="mx-auto max-w-3xl space-y-6 px-4 py-10 sm:px-8">
        <div>
          <p className="text-xs font-bold uppercase tracking-wider text-indigo-600 dark:text-indigo-400">Account</p>
          <h1 className="mt-1 text-3xl font-black text-slate-900 dark:text-white">Profile & Security Settings</h1>
        </div>

        {error && <p role="alert" className="rounded-xl bg-rose-50 px-4 py-3 text-sm text-rose-700">{error}</p>}
        {msg && <p role="status" className="rounded-xl bg-emerald-50 px-4 py-3 text-sm text-emerald-800">{msg}</p>}

        <form onSubmit={saveProfile} className="rf-card space-y-4 p-6">
          <h2 className="text-lg font-bold">Profile Details</h2>
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-medium">Full Name</label>
              <input className="rf-input" required value={fullName} onChange={(e) => setFullName(e.target.value)} />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">Email</label>
              <input className="rf-input opacity-70" disabled value={user?.email || ''} />
            </div>
          </div>
          <button type="submit" className="rf-btn-primary text-xs">Save Profile</button>
        </form>

        <form onSubmit={changePwd} className="rf-card space-y-4 p-6">
          <h2 className="text-lg font-bold">Change Password</h2>
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-medium">Current Password</label>
              <input type="password" required className="rf-input" value={currentPassword} onChange={(e) => setCurrentPassword(e.target.value)} />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">New Password</label>
              <input type="password" required className="rf-input" value={newPassword} onChange={(e) => setNewPassword(e.target.value)} />
            </div>
          </div>
          <button type="submit" className="rf-btn-secondary text-xs">Update Password</button>
        </form>

        <section className="rf-card space-y-4 p-6">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <ShieldCheck className="size-5 text-indigo-600" />
              <h2 className="text-lg font-bold">Two-Factor Authentication (TOTP)</h2>
            </div>
            <span className="text-xs font-bold">{user?.totp_enabled ? 'Enabled' : 'Disabled'}</span>
          </div>

          {!user?.totp_enabled && !totpSetup && (
            <button type="button" onClick={start2fa} className="rf-btn-secondary text-xs">
              Enable 2FA Authenticator
            </button>
          )}

          {totpSetup && (
            <form onSubmit={verify2fa} className="space-y-3 rounded-xl bg-slate-50 p-4 dark:bg-slate-950">
              <p className="text-xs">Add this secret key to Google Authenticator or Authy:</p>
              <code className="block rounded-lg bg-white p-2 font-mono text-xs dark:bg-slate-900">{totpSetup.secret}</code>
              <div className="flex gap-2">
                <input
                  required
                  maxLength={6}
                  placeholder="6-digit code"
                  className="rf-input max-w-44"
                  value={totpCode}
                  onChange={(e) => setTotpCode(e.target.value)}
                />
                <button type="submit" className="rf-btn-primary text-xs">Verify & Enable</button>
              </div>
            </form>
          )}

          {user?.totp_enabled && (
            <form onSubmit={disable2fa} className="flex flex-wrap items-center gap-2">
              <input
                required
                maxLength={6}
                placeholder="Enter 6-digit code to disable"
                className="rf-input max-w-60"
                value={totpCode}
                onChange={(e) => setTotpCode(e.target.value)}
              />
              <button type="submit" className="rf-btn-secondary text-xs text-rose-600">Disable 2FA</button>
            </form>
          )}
        </section>

        <form onSubmit={deleteAccount} className="rf-card space-y-4 border-rose-200 p-6 dark:border-rose-900/60">
          <div className="flex items-center gap-2 text-rose-600 dark:text-rose-400">
            <Trash2 className="size-5" />
            <h2 className="text-lg font-bold">Delete Account & All Data</h2>
          </div>
          <p className="text-xs text-slate-600 dark:text-slate-400">
            This permanently deletes your resumes, encrypted photos, and analyses, cancels active subscriptions, and anonymizes legal billing records.
          </p>
          <div className="flex flex-wrap gap-3">
            <input
              type="password"
              required
              placeholder="Confirm your password"
              className="rf-input max-w-xs"
              value={deletePassword}
              onChange={(e) => setDeletePassword(e.target.value)}
            />
            <button type="submit" className="rounded-xl bg-rose-600 px-4 py-2.5 text-xs font-semibold text-white hover:bg-rose-700">
              Permanently Delete Account
            </button>
          </div>
        </form>
      </div>
    </PageLayout>
  )
}
