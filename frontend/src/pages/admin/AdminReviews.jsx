import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../../services/api.js'
import { AdminLayout } from './AdminLayout.jsx'

export default function AdminReviews() {
  const [data, setData] = useState({ items: [], total: 0, page: 1, page_size: 20 })
  const [filters, setFilters] = useState({ score_range: '', source: '', review_status: '', search: '', sort: 'newest', page: 1 })
  const [error, setError] = useState('')

  useEffect(() => {
    api
      .adminListReviews(filters)
      .then(setData)
      .catch((err) => setError(err.message))
  }, [filters])

  return (
    <AdminLayout
      title="Resume & Score Review"
      subtitle="Personal user data is masked by default. Open an item to run a Score Quality Check."
    >
      {error && <p className="rounded-xl bg-rose-50 px-4 py-3 text-sm text-rose-700">{error}</p>}

      <div className="rf-card grid gap-3 p-4 sm:grid-cols-5">
        <input
          className="rf-input text-xs"
          placeholder="Search job title or email..."
          value={filters.search}
          onChange={(e) => setFilters((f) => ({ ...f, search: e.target.value, page: 1 }))}
        />
        <select
          className="rf-input text-xs"
          value={filters.score_range}
          onChange={(e) => setFilters((f) => ({ ...f, score_range: e.target.value, page: 1 }))}
        >
          <option value="">All Score Ranges</option>
          <option value="strong">Strong (80+)</option>
          <option value="needs_improvement">Needs improvement (50–79)</option>
          <option value="weak">Weak (&lt;50)</option>
        </select>
        <select
          className="rf-input text-xs"
          value={filters.source}
          onChange={(e) => setFilters((f) => ({ ...f, source: e.target.value, page: 1 }))}
        >
          <option value="">All Sources</option>
          <option value="uploaded">Uploaded PDF</option>
          <option value="built">Resume Builder</option>
        </select>
        <select
          className="rf-input text-xs"
          value={filters.review_status}
          onChange={(e) => setFilters((f) => ({ ...f, review_status: e.target.value, page: 1 }))}
        >
          <option value="">All Review States</option>
          <option value="unreviewed">Unreviewed</option>
          <option value="reviewed">Reviewed</option>
          <option value="flagged">Flagged</option>
        </select>
        <select
          className="rf-input text-xs"
          value={filters.sort}
          onChange={(e) => setFilters((f) => ({ ...f, sort: e.target.value }))}
        >
          <option value="newest">Newest first</option>
          <option value="oldest">Oldest first</option>
          <option value="score_desc">Highest score</option>
          <option value="score_asc">Lowest score</option>
        </select>
      </div>

      <div className="rf-card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full min-w-[740px] text-left text-sm">
            <thead className="bg-slate-50 text-xs uppercase text-slate-500 dark:bg-slate-950">
              <tr>
                <th className="px-4 py-3">User (Masked)</th>
                <th className="px-4 py-3">Job Title</th>
                <th className="px-4 py-3">Source</th>
                <th className="px-4 py-3">Score</th>
                <th className="px-4 py-3">Verdict</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {data.items.map((item) => (
                <tr key={item.id}>
                  <td className="px-4 py-3 font-mono text-xs text-slate-500">{item.user_masked}</td>
                  <td className="px-4 py-3 font-semibold">{item.job_title}</td>
                  <td className="px-4 py-3 text-xs capitalize">{item.source}{item.template_used ? ` (${item.template_used})` : ''}</td>
                  <td className="px-4 py-3 font-bold">{item.ats_score}/100</td>
                  <td className="px-4 py-3 text-xs">{item.verdict}</td>
                  <td className="px-4 py-3 text-xs capitalize">{item.review_status}</td>
                  <td className="px-4 py-3">
                    <Link to={`/admin/reviews/${item.id}`} className="rf-btn-secondary px-3 py-1 text-xs">
                      Quality Check
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="flex items-center justify-between border-t border-slate-200 px-4 py-3 text-xs text-slate-500 dark:border-slate-800">
          <span>Showing {data.items.length} of {data.total}</span>
          <div className="flex gap-2">
            <button
              type="button"
              disabled={filters.page <= 1}
              onClick={() => setFilters((f) => ({ ...f, page: f.page - 1 }))}
              className="rf-btn-secondary px-2.5 py-1 text-xs"
            >
              Prev
            </button>
            <button
              type="button"
              disabled={filters.page * data.page_size >= data.total}
              onClick={() => setFilters((f) => ({ ...f, page: f.page + 1 }))}
              className="rf-btn-secondary px-2.5 py-1 text-xs"
            >
              Next
            </button>
          </div>
        </div>
      </div>
    </AdminLayout>
  )
}
