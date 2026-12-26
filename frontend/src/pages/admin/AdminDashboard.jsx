import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../../services/api.js'
import { AdminLayout } from './AdminLayout.jsx'

export default function AdminDashboard() {
  const [data, setData] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    api.adminDashboard().then(setData).catch((err) => setError(err.message))
  }, [])

  return (
    <AdminLayout title="Platform Overview" subtitle="Live operational metrics, test-mode revenue, and AI reliability.">
      {error && <p className="rounded-xl bg-rose-50 px-4 py-3 text-sm text-rose-700">{error}</p>}
      {!data ? (
        <p className="text-sm text-slate-500">Loading admin metrics…</p>
      ) : (
        <>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {[
              ['Total Users', data.total_users, `${data.new_users_week} new this week`],
              ['Total Analyses', data.total_analyses, `Avg ATS Score: ${data.average_ats_score}%`],
              ['Active Subscribers', data.active_subscribers, `Test Revenue: $${data.test_revenue_usd} / PKR ${data.test_revenue_pkr}`],
              ['AI Call Success Rate', `${data.ai_success_rate}%`, `${data.ai_calls_failed} failed · ${data.ai_hallucination_flags} fact flags`],
            ].map(([label, val, sub]) => (
              <article key={label} className="rf-card p-5">
                <p className="text-xs font-medium text-slate-500 dark:text-slate-400">{label}</p>
                <p className="mt-1.5 text-2xl font-black text-slate-900 dark:text-white">{val}</p>
                <p className="mt-1 text-xs text-slate-500">{sub}</p>
              </article>
            ))}
          </div>

          <div className="rf-card p-6">
            <h2 className="text-lg font-bold">Quick Actions</h2>
            <div className="mt-4 flex flex-wrap gap-3">
              <Link to="/admin/reviews" className="rf-btn-primary text-xs">Inspect Resume Scores</Link>
              <Link to="/admin/payments" className="rf-btn-secondary text-xs">Review Manual Payments</Link>
              <Link to="/admin/analytics" className="rf-btn-secondary text-xs">Inspect Scoring Weights</Link>
              <Link to="/admin/audit-logs" className="rf-btn-secondary text-xs">View Audit Log</Link>
            </div>
          </div>
        </>
      )}
    </AdminLayout>
  )
}
