import { Check, Crown, ShieldAlert, Upload } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { PageLayout } from '../components/SiteLayout.jsx'
import { useAuth } from '../context/AuthContext.jsx'
import { api } from '../services/api.js'

const FEATURES = {
  free: [
    '3 ATS analyses per month',
    '1 saved Resume Builder draft',
    'ATS-Safe PDF export',
    '5 AI bullet rewrites per month',
  ],
  pro_monthly: [
    'Unlimited ATS analyses',
    'Unlimited saved resumes',
    'All 3 templates (ATS-Safe, Classic, Modern)',
    'Designed PDF export + optional profile photo',
    '100 AI rewrites / month + Cover letter drafts',
  ],
  pro_yearly: [
    'Everything in Pro Monthly',
    '200 AI rewrites / month',
    'Save 33% compared to monthly billing',
    'Priority quality check & invoice PDFs',
  ],
}

export default function Pricing() {
  const { user } = useAuth()
  const navigate = useNavigate()
  const [plans, setPlans] = useState([])
  const [currency, setCurrency] = useState('USD')
  const [provider, setProvider] = useState('local_sandbox')
  const [manualPlan, setManualPlan] = useState('pro_monthly')
  const [manualNote, setManualNote] = useState('')
  const [manualFile, setManualFile] = useState(null)
  const [manualDone, setManualDone] = useState(false)
  const [busyPlan, setBusyPlan] = useState('')
  const [error, setError] = useState('')

  useEffect(() => {
    api.listPlans().then(setPlans).catch((err) => setError(err.message))
  }, [])

  const startCheckout = async (planCode) => {
    if (!user) {
      navigate('/signup')
      return
    }
    setError('')
    setBusyPlan(planCode)
    try {
      const res = await api.createCheckout({ plan_code: planCode, provider, currency })
      window.location.href = res.checkout_url
    } catch (err) {
      setError(err.message)
      setBusyPlan('')
    }
  }

  const submitManual = async (e) => {
    e.preventDefault()
    if (!user) {
      navigate('/login')
      return
    }
    if (!manualFile) {
      setError('Attach your bank transfer or Easypaisa receipt screenshot.')
      return
    }
    setError('')
    try {
      await api.submitManualPayment(manualPlan, manualNote, manualFile)
      setManualDone(true)
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <PageLayout>
      <div className="mx-auto max-w-6xl px-4 py-12 sm:px-8">
        <div className="mb-8 flex items-center justify-center gap-2 rounded-xl border border-amber-300 bg-amber-50 px-4 py-2.5 text-xs font-semibold text-amber-900 dark:border-amber-800 dark:bg-amber-950/50 dark:text-amber-200">
          <ShieldAlert className="size-4 shrink-0" />
          Test mode: no real money is charged. Supports Stripe Test Mode, Local Pakistan Sandbox (Safepay), and Manual Bank/Easypaisa review.
        </div>

        <div className="text-center">
          <h1 className="text-3xl font-black tracking-tight text-slate-900 dark:text-white sm:text-4xl">
            Simple Freemium Plans
          </h1>
          <p className="mt-2 text-sm text-slate-600 dark:text-slate-400">
            Start free or unlock unlimited ATS simulations, Designed PDFs, and AI cover letters.
          </p>

          <div className="mt-6 flex flex-wrap items-center justify-center gap-4">
            <div className="inline-flex rounded-xl border border-slate-200 bg-white p-1 dark:border-slate-800 dark:bg-slate-900">
              {['USD', 'PKR'].map((c) => (
                <button
                  key={c}
                  type="button"
                  onClick={() => setCurrency(c)}
                  className={`rounded-lg px-3 py-1.5 text-xs font-bold ${
                    currency === c ? 'bg-indigo-600 text-white' : 'text-slate-600 dark:text-slate-300'
                  }`}
                >
                  {c}
                </button>
              ))}
            </div>

            <div className="inline-flex rounded-xl border border-slate-200 bg-white p-1 dark:border-slate-800 dark:bg-slate-900">
              {[
                ['local_sandbox', 'Local Gateway Sandbox'],
                ['stripe', 'Stripe Test Mode'],
              ].map(([code, label]) => (
                <button
                  key={code}
                  type="button"
                  onClick={() => setProvider(code)}
                  className={`rounded-lg px-3 py-1.5 text-xs font-bold ${
                    provider === code ? 'bg-indigo-600 text-white' : 'text-slate-600 dark:text-slate-300'
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>
          </div>
        </div>

        {error && <p role="alert" className="mt-6 rounded-xl bg-rose-50 px-4 py-3 text-sm text-rose-700">{error}</p>}

        <div className="mt-10 grid gap-6 md:grid-cols-3">
          {plans.map((p) => {
            const isPro = p.code !== 'free'
            const priceLabel =
              p.code === 'free'
                ? 'Free'
                : currency === 'PKR'
                  ? `PKR ${p.price_pkr.toLocaleString()}`
                  : `$${(p.price_usd_cents / 100).toFixed(0)}`
            return (
              <article
                key={p.id}
                className={`rf-card flex flex-col justify-between p-6 ${
                  p.code === 'pro_monthly' ? 'border-indigo-500 ring-2 ring-indigo-500/20' : ''
                }`}
              >
                <div>
                  <div className="flex items-center justify-between">
                    <h2 className="text-lg font-bold text-slate-900 dark:text-white">{p.name}</h2>
                    {isPro && <Crown className="size-5 text-indigo-600 dark:text-indigo-400" />}
                  </div>
                  <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">{p.description}</p>
                  <p className="mt-5 text-3xl font-black text-slate-900 dark:text-white">
                    {priceLabel}
                    {p.interval !== 'none' && (
                      <span className="text-sm font-medium text-slate-400"> / {p.interval}</span>
                    )}
                  </p>
                  <ul className="mt-6 space-y-2.5 text-sm text-slate-600 dark:text-slate-300">
                    {(FEATURES[p.code] || []).map((f) => (
                      <li key={f} className="flex items-start gap-2">
                        <Check className="mt-0.5 size-4 shrink-0 text-emerald-600 dark:text-emerald-400" />
                        <span>{f}</span>
                      </li>
                    ))}
                  </ul>
                </div>

                <div className="mt-8">
                  {p.code === 'free' ? (
                    <Link to={user ? '/dashboard' : '/signup'} className="rf-btn-secondary w-full">
                      {user ? 'Go to Dashboard' : 'Get Started Free'}
                    </Link>
                  ) : (
                    <button
                      type="button"
                      disabled={busyPlan === p.code}
                      onClick={() => startCheckout(p.code)}
                      className="rf-btn-primary w-full"
                    >
                      {busyPlan === p.code ? 'Redirecting…' : `Upgrade to ${p.name}`}
                    </button>
                  )}
                </div>
              </article>
            )
          })}
        </div>

        {/* Manual Bank / Easypaisa Option */}
        <section className="mt-12 rf-card p-6 sm:p-8">
          <h2 className="text-lg font-bold text-slate-900 dark:text-white">
            Manual Bank Transfer / Easypaisa (Pakistan)
          </h2>
          <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
            Upload a test payment screenshot for manual admin approval (no real money required).
          </p>
          {manualDone ? (
            <div className="mt-4 rounded-xl bg-emerald-50 p-4 text-sm text-emerald-800 dark:bg-emerald-950/50 dark:text-emerald-300">
              Transfer proof submitted! An admin will review and activate your Pro plan shortly. Track status in{' '}
              <Link to="/billing" className="font-bold underline">Billing</Link>.
            </div>
          ) : (
            <form onSubmit={submitManual} className="mt-5 grid gap-4 sm:grid-cols-4">
              <select className="rf-input" value={manualPlan} onChange={(e) => setManualPlan(e.target.value)}>
                <option value="pro_monthly">Pro Monthly (PKR 1,500)</option>
                <option value="pro_yearly">Pro Yearly (PKR 12,000)</option>
              </select>
              <input
                className="rf-input"
                placeholder="TX Reference / Sender Note"
                value={manualNote}
                onChange={(e) => setManualNote(e.target.value)}
              />
              <label className="rf-btn-secondary cursor-pointer">
                <Upload className="size-4" />
                {manualFile ? manualFile.name : 'Upload Screenshot/PDF'}
                <input
                  type="file"
                  accept=".jpg,.jpeg,.png,.pdf"
                  className="sr-only"
                  onChange={(e) => setManualFile(e.target.files?.[0] || null)}
                />
              </label>
              <button type="submit" className="rf-btn-primary">Submit for Approval</button>
            </form>
          )}
        </section>
      </div>
    </PageLayout>
  )
}
