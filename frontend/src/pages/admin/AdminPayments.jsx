import { useEffect, useState } from 'react'
import { api } from '../../services/api.js'
import { AdminLayout } from './AdminLayout.jsx'

export default function AdminPayments() {
  const [data, setData] = useState({ items: [], total: 0 })
  const [statusFilter, setStatusFilter] = useState('')
  const [proofUrl, setProofUrl] = useState('')
  const [msg, setMsg] = useState('')
  const [error, setError] = useState('')

  const load = () =>
    api
      .adminListPayments({ status: statusFilter })
      .then(setData)
      .catch((err) => setError(err.message))

  useEffect(() => {
    load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [statusFilter])

  const viewProof = async (id) => {
    try {
      const blob = await api.adminViewPaymentProof(id)
      setProofUrl(URL.createObjectURL(blob))
    } catch (err) {
      setError(err.message)
    }
  }

  const approve = async (id) => {
    try {
      await api.adminApproveManualPayment(id, 'Approved by admin')
      setMsg('Manual payment approved and Pro plan activated.')
      load()
    } catch (err) {
      setError(err.message)
    }
  }

  const reject = async (id) => {
    try {
      await api.adminRejectManualPayment(id, 'Rejected by admin')
      setMsg('Manual payment rejected.')
      load()
    } catch (err) {
      setError(err.message)
    }
  }

  const refund = async (id) => {
    if (!window.confirm('Issue a test-mode refund for this payment?')) return
    try {
      await api.adminRefundPayment(id)
      setMsg('Test-mode refund completed.')
      load()
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <AdminLayout title="Payments & Subscriptions" subtitle="Review manual bank/Easypaisa transfers, filter statuses, and issue test-mode refunds.">
      {error && <p className="rounded-xl bg-rose-50 px-4 py-3 text-sm text-rose-700">{error}</p>}
      {msg && <p className="rounded-xl bg-emerald-50 px-4 py-3 text-sm text-emerald-800">{msg}</p>}

      <div className="rf-card flex items-center gap-3 p-4">
        <span className="text-xs font-semibold">Filter status:</span>
        <select className="rf-input max-w-48 text-xs" value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
          <option value="">All</option>
          <option value="pending">Pending</option>
          <option value="succeeded">Succeeded</option>
          <option value="failed">Failed</option>
          <option value="refunded">Refunded</option>
          <option value="rejected">Rejected</option>
        </select>
      </div>

      {proofUrl && (
        <div className="rf-card p-4">
          <div className="mb-2 flex justify-between">
            <p className="text-xs font-bold">Decrypted Transfer Proof</p>
            <button type="button" onClick={() => setProofUrl('')} className="text-xs text-rose-600">Close</button>
          </div>
          <img src={proofUrl} alt="Payment proof" className="max-h-80 rounded-xl border" />
        </div>
      )}

      <div className="rf-card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full min-w-[720px] text-left text-sm">
            <thead className="bg-slate-50 text-xs uppercase text-slate-500 dark:bg-slate-950">
              <tr>
                <th className="px-4 py-3">Invoice</th>
                <th className="px-4 py-3">User (Masked)</th>
                <th className="px-4 py-3">Plan / Gateway</th>
                <th className="px-4 py-3">Amount</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {data.items.map((p) => (
                <tr key={p.id}>
                  <td className="px-4 py-3 font-mono text-xs">{p.invoice_number}</td>
                  <td className="px-4 py-3 text-xs">{p.user_masked}</td>
                  <td className="px-4 py-3 text-xs">{p.plan_name} · {p.provider}</td>
                  <td className="px-4 py-3 font-semibold">
                    {p.currency === 'PKR' ? `PKR ${p.amount_cents / 100}` : `$${(p.amount_cents / 100).toFixed(2)}`}
                  </td>
                  <td className="px-4 py-3 text-xs capitalize">{p.status}</td>
                  <td className="px-4 py-3">
                    <div className="flex flex-wrap gap-1.5">
                      {p.has_proof && (
                        <button type="button" onClick={() => viewProof(p.id)} className="rf-btn-secondary px-2.5 py-1 text-xs">
                          Proof
                        </button>
                      )}
                      {p.provider === 'manual' && p.status === 'pending' && (
                        <>
                          <button type="button" onClick={() => approve(p.id)} className="rf-btn-primary px-2.5 py-1 text-xs">
                            Approve
                          </button>
                          <button type="button" onClick={() => reject(p.id)} className="rf-btn-secondary px-2.5 py-1 text-xs text-rose-600">
                            Reject
                          </button>
                        </>
                      )}
                      {p.status === 'succeeded' && (
                        <button type="button" onClick={() => refund(p.id)} className="rf-btn-secondary px-2.5 py-1 text-xs">
                          Test Refund
                        </button>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </AdminLayout>
  )
}
