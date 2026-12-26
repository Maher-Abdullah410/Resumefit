import { Download, ShieldAlert } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { PageLayout } from '../components/SiteLayout.jsx'
import { api, triggerBlobDownload } from '../services/api.js'

export default function Billing() {
  const [subInfo, setSubInfo] = useState(null)
  const [payments, setPayments] = useState([])
  const [loading, setLoading] = useState(true)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')

  const load = async () => {
    setLoading(true)
    try {
      const [s, p] = await Promise.all([api.getSubscription(), api.listPayments()])
      setSubInfo(s)
      setPayments(p)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
  }, [])

  const cancelSub = async () => {
    if (!window.confirm('Cancel your Pro subscription? Access continues until the end of the current period.')) return
    try {
      const res = await api.cancelSubscription()
      setMessage(res.message)
      load()
    } catch (err) {
      setError(err.message)
    }
  }

  const downloadInvoice = async (p) => {
    try {
      const blob = await api.downloadInvoicePdf(p.id)
      triggerBlobDownload(blob, `${p.invoice_number}.pdf`)
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <PageLayout>
      <div className="mx-auto max-w-5xl px-4 py-10 sm:px-8">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="text-xs font-bold uppercase tracking-wider text-indigo-600 dark:text-indigo-400">Billing</p>
            <h1 className="mt-1 text-3xl font-black text-slate-900 dark:text-white">Subscription & Invoices</h1>
          </div>
          <Link to="/pricing" className="rf-btn-primary text-xs">Change / Upgrade Plan</Link>
        </div>

        <div className="mt-4 flex items-center gap-2 rounded-xl border border-amber-200 bg-amber-50 px-4 py-2 text-xs text-amber-900 dark:border-amber-800 dark:bg-amber-950/40 dark:text-amber-200">
          <ShieldAlert className="size-4 shrink-0" />
          Test mode: no real money is charged.
        </div>

        {error && <p className="mt-4 rounded-xl bg-rose-50 px-4 py-3 text-sm text-rose-700">{error}</p>}
        {message && <p className="mt-4 rounded-xl bg-emerald-50 px-4 py-3 text-sm text-emerald-800">{message}</p>}

        {loading ? (
          <p className="mt-8 text-sm text-slate-500">Loading billing details…</p>
        ) : (
          <>
            <section className="mt-6 rf-card p-6">
              <div className="flex flex-wrap items-center justify-between gap-4">
                <div>
                  <p className="text-xs text-slate-500">Current Effective Plan</p>
                  <h2 className="mt-1 text-2xl font-black text-slate-900 dark:text-white">{subInfo?.plan_name}</h2>
                  {subInfo?.subscription ? (
                    <p className="mt-1 text-xs text-slate-500">
                      Status: <span className="font-semibold capitalize">{subInfo.subscription.status}</span> ·
                      Renews/Ends: {new Date(subInfo.subscription.current_period_end).toLocaleDateString()}
                      {subInfo.subscription.cancel_at_period_end ? ' (Cancels at period end)' : ''}
                    </p>
                  ) : (
                    <p className="mt-1 text-xs text-slate-500">Free tier active</p>
                  )}
                </div>
                {subInfo?.subscription?.status === 'active' && !subInfo.subscription.cancel_at_period_end && (
                  <button type="button" onClick={cancelSub} className="rf-btn-secondary text-xs text-rose-600">
                    Cancel Subscription
                  </button>
                )}
              </div>
            </section>

            <section className="mt-6 rf-card overflow-hidden">
              <div className="border-b border-slate-200 px-5 py-4 dark:border-slate-800">
                <h2 className="text-lg font-bold">Payment History</h2>
              </div>
              {payments.length === 0 ? (
                <p className="p-6 text-sm text-slate-500">No payments recorded yet.</p>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full min-w-[600px] text-left text-sm">
                    <thead className="bg-slate-50 text-xs uppercase text-slate-500 dark:bg-slate-950">
                      <tr>
                        <th className="px-5 py-3">Date</th>
                        <th className="px-5 py-3">Invoice</th>
                        <th className="px-5 py-3">Gateway</th>
                        <th className="px-5 py-3">Amount</th>
                        <th className="px-5 py-3">Status</th>
                        <th className="px-5 py-3">Receipt</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                      {payments.map((p) => (
                        <tr key={p.id}>
                          <td className="px-5 py-3 text-slate-500">{new Date(p.created_at).toLocaleDateString()}</td>
                          <td className="px-5 py-3 font-mono text-xs font-semibold">{p.invoice_number}</td>
                          <td className="px-5 py-3 capitalize">{p.provider}</td>
                          <td className="px-5 py-3 font-semibold">
                            {p.currency === 'PKR' ? `PKR ${p.amount_cents / 100}` : `$${(p.amount_cents / 100).toFixed(2)}`}
                          </td>
                          <td className="px-5 py-3 capitalize">{p.status}</td>
                          <td className="px-5 py-3">
                            <button type="button" onClick={() => downloadInvoice(p)} className="rf-btn-secondary px-2.5 py-1 text-xs">
                              <Download className="size-3.5" /> PDF
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </section>
          </>
        )}
      </div>
    </PageLayout>
  )
}
