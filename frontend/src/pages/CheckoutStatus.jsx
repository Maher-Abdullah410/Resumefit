import { CheckCircle2, XCircle } from 'lucide-react'
import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { PageLayout } from '../components/SiteLayout.jsx'

export function CheckoutSuccess() {
  return (
    <PageLayout>
      <div className="mx-auto max-w-md px-4 py-16 text-center">
        <div className="rf-card p-8">
          <CheckCircle2 className="mx-auto size-12 text-emerald-600" />
          <h1 className="mt-4 text-2xl font-black">Payment Completed (Test Mode)</h1>
          <p className="mt-2 text-sm text-slate-600 dark:text-slate-400">
            No real money was charged. Your Pro subscription status updates via webhook and is visible on your Billing page.
          </p>
          <div className="mt-6 flex justify-center gap-3">
            <Link to="/billing" className="rf-btn-secondary">View Billing</Link>
            <Link to="/dashboard" className="rf-btn-primary">Go to Dashboard</Link>
          </div>
        </div>
      </div>
    </PageLayout>
  )
}

export function CheckoutCancel() {
  return (
    <PageLayout>
      <div className="mx-auto max-w-md px-4 py-16 text-center">
        <div className="rf-card p-8">
          <XCircle className="mx-auto size-12 text-rose-500" />
          <h1 className="mt-4 text-2xl font-black">Checkout Canceled</h1>
          <p className="mt-2 text-sm text-slate-600 dark:text-slate-400">
            Your plan was not changed. You can upgrade anytime from the Pricing page.
          </p>
          <Link to="/pricing" className="rf-btn-primary mt-6">Back to Pricing</Link>
        </div>
      </div>
    </PageLayout>
  )
}

export function LocalSandboxCheckout() {
  const [params] = useSearchParams()
  const [done, setDone] = useState(false)
  const planName = params.get('plan_name') || 'Pro Plan'
  const currency = params.get('currency') || 'PKR'
  const amount = Number(params.get('amount') || 0)
  const displayAmount = currency === 'PKR' ? `PKR ${(amount / 100).toLocaleString()}` : `$${(amount / 100).toFixed(2)}`

  return (
    <PageLayout>
      <div className="mx-auto max-w-md px-4 py-14">
        <div className="rf-card p-8">
          <span className="rounded-full bg-amber-50 px-3 py-1 text-xs font-bold text-amber-800">
            Safepay / Local Pakistan Sandbox (Test Mode)
          </span>
          <h1 className="mt-4 text-2xl font-black">{planName}</h1>
          <p className="mt-1 text-lg font-bold text-indigo-600">{displayAmount}</p>
          <p className="mt-3 text-xs text-slate-500">
            Simulated hosted gateway page. No real card or mobile wallet is charged. In automated tests and local demos, webhooks complete this session securely.
          </p>
          {done ? (
            <div className="mt-6 space-y-3">
              <p className="rounded-xl bg-emerald-50 p-3 text-xs text-emerald-800">
                Sandbox checkout confirmed! Click below to continue.
              </p>
              <Link to="/checkout/success" className="rf-btn-primary w-full">Continue to Success Page</Link>
            </div>
          ) : (
            <div className="mt-6 flex gap-3">
              <Link to="/checkout/cancel" className="rf-btn-secondary flex-1">Cancel</Link>
              <button type="button" onClick={() => setDone(true)} className="rf-btn-primary flex-1">
                Simulate Pay (Test)
              </button>
            </div>
          )}
        </div>
      </div>
    </PageLayout>
  )
}
