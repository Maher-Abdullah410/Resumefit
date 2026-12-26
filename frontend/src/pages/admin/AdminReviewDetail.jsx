import { CheckCircle2, Eye, ShieldAlert } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api } from '../../services/api.js'
import { AdminLayout } from './AdminLayout.jsx'

export default function AdminReviewDetail() {
  const { analysisId } = useParams()
  const [detail, setDetail] = useState(null)
  const [revealReason, setRevealReason] = useState('')
  const [unmasked, setUnmasked] = useState(null)
  const [status, setStatus] = useState('reviewed')
  const [note, setNote] = useState('')
  const [msg, setMsg] = useState('')
  const [error, setError] = useState('')

  useEffect(() => {
    api
      .adminReviewDetail(analysisId)
      .then((d) => {
        setDetail(d)
        setStatus(d.review_status === 'unreviewed' ? 'reviewed' : d.review_status)
        setNote(d.admin_note || '')
      })
      .catch((err) => setError(err.message))
  }, [analysisId])

  const handleReveal = async (e) => {
    e.preventDefault()
    setError('')
    try {
      const res = await api.adminRevealReview(analysisId, revealReason)
      setUnmasked(res)
      setMsg('Content revealed and logged in immutable audit log.')
    } catch (err) {
      setError(err.message)
    }
  }

  const saveStatus = async (e) => {
    e.preventDefault()
    setError('')
    try {
      await api.adminUpdateReviewStatus(analysisId, status, note)
      setMsg(`Marked as ${status} and audit-logged.`)
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <AdminLayout title="Score Quality Check" subtitle="Deterministic scorer consistency check, improvement potential, and audited content reveal.">
      <Link to="/admin/reviews" className="text-xs font-semibold text-indigo-600 hover:underline">← Back to Reviews</Link>
      {error && <p className="rounded-xl bg-rose-50 px-4 py-3 text-sm text-rose-700">{error}</p>}
      {msg && <p className="rounded-xl bg-emerald-50 px-4 py-3 text-sm text-emerald-800">{msg}</p>}

      {detail && (
        <div className="space-y-6">
          <section className="rf-card grid gap-6 p-6 md:grid-cols-3">
            <div>
              <p className="text-xs text-slate-500">Stored vs Recomputed Score</p>
              <p className="mt-1 text-3xl font-black">
                {detail.stored_score} / <span className="text-indigo-600">{detail.recomputed_score}</span>
              </p>
              <p className="mt-1 inline-flex items-center gap-1 text-xs font-semibold text-emerald-600">
                <CheckCircle2 className="size-3.5" />
                {detail.is_consistent ? 'Consistent (Deterministic match)' : 'Weights changed since analysis'}
              </p>
            </div>
            <div>
              <p className="text-xs text-slate-500">Verdict & Breakdown</p>
              <p className="mt-1 text-lg font-bold">{detail.verdict}</p>
              <p className="mt-1 text-xs text-slate-500">
                KW: {detail.breakdown.keyword_score}% · Fmt: {detail.breakdown.formatting_score}% · Comp: {detail.breakdown.completeness_score}%
              </p>
            </div>
            <div>
              <p className="text-xs text-slate-500">Improvement Potential</p>
              <p className="mt-1 text-2xl font-black text-emerald-600">
                Up to {detail.improvement_potential.max_achievable_score}/100
              </p>
              <p className="mt-1 text-xs text-slate-500">User: {detail.user_masked}</p>
            </div>
          </section>

          <section className="rf-card p-6">
            <h2 className="text-lg font-bold">Top 5 Score-Raising Fixes</h2>
            <ul className="mt-3 space-y-2 text-sm">
              {detail.improvement_potential.top_fixes.map((f, i) => (
                <li key={i} className="rounded-xl bg-slate-50 p-3 dark:bg-slate-950">
                  <span className="font-bold text-indigo-600">+{f.estimated_gain} pts ({f.category}): </span>
                  {f.fix}
                </li>
              ))}
            </ul>
          </section>

          <section className="rf-card space-y-4 p-6">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-bold">
                {unmasked ? 'Unmasked Resume Content (Audited)' : 'Masked Resume Content (Privacy Default)'}
              </h2>
              <span className="inline-flex items-center gap-1 rounded-full bg-amber-50 px-3 py-1 text-xs font-semibold text-amber-800">
                <ShieldAlert className="size-3.5" /> {unmasked ? 'Revealed' : 'PII Redacted'}
              </span>
            </div>

            {unmasked?.photo_data_uri && (
              <img src={unmasked.photo_data_uri} alt="Revealed profile" className="size-20 rounded-full border object-cover" />
            )}

            <pre className="max-h-72 overflow-y-auto whitespace-pre-wrap rounded-xl bg-slate-50 p-4 font-mono text-xs dark:bg-slate-950">
              {unmasked ? unmasked.unmasked_resume_text : detail.masked_resume_text}
            </pre>

            {!unmasked && (
              <form onSubmit={handleReveal} className="flex flex-wrap gap-2 border-t border-slate-200 pt-4 dark:border-slate-800">
                <input
                  required
                  minLength={5}
                  className="rf-input flex-1 text-xs"
                  placeholder="Enter mandatory support/quality reason to reveal unmasked text & photo..."
                  value={revealReason}
                  onChange={(e) => setRevealReason(e.target.value)}
                />
                <button type="submit" className="rf-btn-secondary text-xs">
                  <Eye className="size-4" /> Reveal Content (Audit Logged)
                </button>
              </form>
            )}
          </section>

          <form onSubmit={saveStatus} className="rf-card space-y-4 p-6">
            <h2 className="text-lg font-bold">Review Decision</h2>
            <div className="grid gap-4 sm:grid-cols-3">
              <select className="rf-input" value={status} onChange={(e) => setStatus(e.target.value)}>
                <option value="reviewed">Reviewed</option>
                <option value="flagged">Flagged</option>
                <option value="unreviewed">Unreviewed</option>
              </select>
              <input
                className="rf-input sm:col-span-2"
                placeholder="Internal admin note..."
                value={note}
                onChange={(e) => setNote(e.target.value)}
              />
            </div>
            <button type="submit" className="rf-btn-primary text-xs">Save Review Decision</button>
          </form>
        </div>
      )}
    </AdminLayout>
  )
}
