import { Download } from 'lucide-react'
import { useEffect, useState } from 'react'
import { api, triggerBlobDownload } from '../../services/api.js'
import { AdminLayout } from './AdminLayout.jsx'

export default function AdminAuditLog() {
  const [data, setData] = useState({ items: [], total: 0 })
  const [action, setAction] = useState('')
  const [error, setError] = useState('')

  useEffect(() => {
    api
      .adminListAuditLogs({ action })
      .then(setData)
      .catch((err) => setError(err.message))
  }, [action])

  const exportCsv = async () => {
    try {
      const blob = await api.adminExportAuditCsv()
      triggerBlobDownload(blob, 'resumefit_audit_logs.csv')
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <AdminLayout title="Immutable Audit Log" subtitle="Append-only trail of admin reveals, review decisions, user changes, and payment actions.">
      {error && <p className="rounded-xl bg-rose-50 px-4 py-3 text-sm text-rose-700">{error}</p>}

      <div className="rf-card flex flex-wrap items-center justify-between gap-3 p-4">
        <input
          className="rf-input max-w-xs text-xs"
          placeholder="Filter by action (e.g. reveal)..."
          value={action}
          onChange={(e) => setAction(e.target.value)}
        />
        <button type="button" onClick={exportCsv} className="rf-btn-secondary text-xs">
          <Download className="size-3.5" /> Export CSV
        </button>
      </div>

      <div className="rf-card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full min-w-[720px] text-left text-xs">
            <thead className="bg-slate-50 uppercase text-slate-500 dark:bg-slate-950">
              <tr>
                <th className="px-4 py-3">Timestamp</th>
                <th className="px-4 py-3">Actor</th>
                <th className="px-4 py-3">Action</th>
                <th className="px-4 py-3">Target</th>
                <th className="px-4 py-3">Reason</th>
                <th className="px-4 py-3">IP</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {data.items.map((r) => (
                <tr key={r.id}>
                  <td className="px-4 py-3 text-slate-500">{new Date(r.created_at).toLocaleString()}</td>
                  <td className="px-4 py-3 font-mono">{r.actor_email_masked}</td>
                  <td className="px-4 py-3 font-semibold">{r.action}</td>
                  <td className="px-4 py-3">{r.target_type}:{r.target_id.slice(0, 8)}</td>
                  <td className="px-4 py-3">{r.reason || '—'}</td>
                  <td className="px-4 py-3 text-slate-500">{r.ip_address || '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </AdminLayout>
  )
}
