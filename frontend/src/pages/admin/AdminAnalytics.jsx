import { useEffect, useState } from 'react'
import { api } from '../../services/api.js'
import { AdminLayout } from './AdminLayout.jsx'

export default function AdminAnalytics() {
  const [analytics, setAnalytics] = useState(null)
  const [weights, setWeights] = useState({ keyword_weight: 0.5, formatting_weight: 0.25, completeness_weight: 0.25 })
  const [testResume, setTestResume] = useState('')
  const [testJd, setTestJd] = useState('')
  const [testResult, setTestResult] = useState(null)
  const [msg, setMsg] = useState('')
  const [error, setError] = useState('')

  useEffect(() => {
    Promise.all([api.adminAnalytics(), api.adminGetScoringConfig()])
      .then(([a, w]) => {
        setAnalytics(a)
        setWeights({
          keyword_weight: w.keyword_weight,
          formatting_weight: w.formatting_weight,
          completeness_weight: w.completeness_weight,
        })
      })
      .catch((err) => setError(err.message))
  }, [])

  const saveWeights = async (e) => {
    e.preventDefault()
    if (!window.confirm('Confirm updating global ATS scoring weights? This is audit-logged.')) return
    setError('')
    try {
      await api.adminUpdateScoringConfig({ ...weights, confirm: true })
      setMsg('Scoring weights updated and audit-logged.')
    } catch (err) {
      setError(err.message)
    }
  }

  const runTestScorer = async (e) => {
    e.preventDefault()
    setError('')
    try {
      const res = await api.adminTestScoringConfig({
        resume_text: testResume,
        job_description: testJd,
        ...weights,
      })
      setTestResult(res)
    } catch (err) {
      setError(err.message)
    }
  }

  const maxHist = analytics ? Math.max(1, ...analytics.histogram.map((h) => h.count)) : 1

  return (
    <AdminLayout title="Score Analytics & Rules" subtitle="Score distribution, missing-keyword trends, AI monitor, and scoring-weight sandbox.">
      {error && <p className="rounded-xl bg-rose-50 px-4 py-3 text-sm text-rose-700">{error}</p>}
      {msg && <p className="rounded-xl bg-emerald-50 px-4 py-3 text-sm text-emerald-800">{msg}</p>}

      {analytics && (
        <div className="grid gap-6 lg:grid-cols-2">
          <section className="rf-card p-6">
            <h2 className="text-lg font-bold">ATS Score Distribution</h2>
            <div className="mt-4 space-y-3">
              {analytics.histogram.map((b) => (
                <div key={b.range}>
                  <div className="mb-1 flex justify-between text-xs font-semibold">
                    <span>{b.range}</span>
                    <span>{b.count}</span>
                  </div>
                  <div className="h-2.5 overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
                    <div className="h-full rounded-full bg-indigo-600" style={{ width: `${(b.count / maxHist) * 100}%` }} />
                  </div>
                </div>
              ))}
            </div>
          </section>

          <section className="rf-card p-6">
            <h2 className="text-lg font-bold">AI Usage & Reliability Monitor</h2>
            <div className="mt-4 grid grid-cols-2 gap-3 text-sm">
              <div className="rounded-xl bg-slate-50 p-3 dark:bg-slate-950">
                <p className="text-xs text-slate-500">Total AI Calls</p>
                <p className="text-xl font-black">{analytics.ai_monitor.total_calls}</p>
              </div>
              <div className="rounded-xl bg-slate-50 p-3 dark:bg-slate-950">
                <p className="text-xs text-slate-500">Failures / Retries</p>
                <p className="text-xl font-black">{analytics.ai_monitor.failures} / {analytics.ai_monitor.retries}</p>
              </div>
              <div className="rounded-xl bg-slate-50 p-3 dark:bg-slate-950">
                <p className="text-xs text-slate-500">Invented-Fact Flags</p>
                <p className="text-xl font-black text-amber-600">{analytics.ai_monitor.flagged_hallucinations}</p>
              </div>
              <div className="rounded-xl bg-slate-50 p-3 dark:bg-slate-950">
                <p className="text-xs text-slate-500">Templates Tracked</p>
                <p className="text-xl font-black">{analytics.average_by_template.length}</p>
              </div>
            </div>
          </section>

          <section className="rf-card p-6">
            <h2 className="text-lg font-bold">Top Missing Keywords</h2>
            <ul className="mt-3 space-y-1.5 text-sm">
              {analytics.top_missing_keywords.map((k) => (
                <li key={k.keyword} className="flex justify-between">
                  <span>{k.keyword}</span>
                  <span className="font-bold text-indigo-600">{k.count}</span>
                </li>
              ))}
            </ul>
          </section>

          <section className="rf-card p-6">
            <h2 className="text-lg font-bold">Top Formatting Problems</h2>
            <ul className="mt-3 space-y-1.5 text-xs">
              {analytics.top_formatting_issues.map((i) => (
                <li key={i.issue} className="flex justify-between gap-2">
                  <span>{i.issue}</span>
                  <span className="font-bold">{i.count}</span>
                </li>
              ))}
            </ul>
          </section>
        </div>
      )}

      <section className="rf-card space-y-4 p-6">
        <h2 className="text-lg font-bold">Scoring-Rule Weights & Validation Sandbox</h2>
        <form onSubmit={saveWeights} className="grid gap-4 sm:grid-cols-4">
          <div>
            <label className="mb-1 block text-xs font-medium">Keyword Weight</label>
            <input type="number" step="0.05" min="0" max="1" className="rf-input" value={weights.keyword_weight} onChange={(e) => setWeights((w) => ({ ...w, keyword_weight: Number(e.target.value) }))} />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium">Formatting Weight</label>
            <input type="number" step="0.05" min="0" max="1" className="rf-input" value={weights.formatting_weight} onChange={(e) => setWeights((w) => ({ ...w, formatting_weight: Number(e.target.value) }))} />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium">Completeness Weight</label>
            <input type="number" step="0.05" min="0" max="1" className="rf-input" value={weights.completeness_weight} onChange={(e) => setWeights((w) => ({ ...w, completeness_weight: Number(e.target.value) }))} />
          </div>
          <div className="flex items-end">
            <button type="submit" className="rf-btn-primary w-full text-xs">Confirm & Save Weights</button>
          </div>
        </form>

        <form onSubmit={runTestScorer} className="space-y-3 border-t border-slate-200 pt-4 dark:border-slate-800">
          <p className="text-xs font-bold">Test Scorer Validation</p>
          <div className="grid gap-3 sm:grid-cols-2">
            <textarea rows={3} required minLength={50} className="rf-input text-xs" placeholder="Sample resume text..." value={testResume} onChange={(e) => setTestResume(e.target.value)} />
            <textarea rows={3} required minLength={30} className="rf-input text-xs" placeholder="Sample job description..." value={testJd} onChange={(e) => setTestJd(e.target.value)} />
          </div>
          <button type="submit" className="rf-btn-secondary text-xs">Run Test Scorer</button>
          {testResult && (
            <p className="text-xs font-semibold text-indigo-600">
              Test Score: {testResult.ats_score}/100 (KW {testResult.keyword_score}%, Fmt {testResult.formatting_score}%, Comp {testResult.completeness_score}%)
            </p>
          )}
        </form>
      </section>
    </AdminLayout>
  )
}
