import { ArrowRight, CheckCircle2, FileCheck2, Layers, Shield, Sparkles, Wand2 } from 'lucide-react'
import { Link } from 'react-router-dom'
import { PageLayout } from '../components/SiteLayout.jsx'
import { ScoreGauge } from '../components/ui/ScoreGauge.jsx'

const features = [
  {
    icon: FileCheck2,
    title: 'Real-Time ATS Simulator',
    desc: 'Deterministic 50/25/25 scoring across keyword match (with stemming & synonyms), formatting, and section completeness.',
  },
  {
    icon: Wand2,
    title: 'Honest AI Bullet Rewriting',
    desc: 'LangChain + Google Gemini rewrites selected bullets aligned to your target JD — with an automatic invented-fact guard.',
  },
  {
    icon: Layers,
    title: 'Beginner Resume Builder',
    desc: '8-step guided wizard designed for students and fresh graduates with content rules, 3 templates, and ATS-Safe PDF export.',
  },
]

export default function Home() {
  return (
    <PageLayout>
      <section className="relative overflow-hidden bg-gradient-to-br from-indigo-50 via-white to-sky-50 dark:from-slate-950 dark:via-[#0B1120] dark:to-indigo-950/30">
        <div className="mx-auto grid max-w-7xl items-center gap-12 px-4 py-16 sm:px-8 lg:grid-cols-2 lg:py-24">
          <div>
            <span className="inline-flex items-center gap-2 rounded-full border border-indigo-200 bg-white px-3.5 py-1 text-xs font-semibold text-indigo-700 shadow-sm dark:border-indigo-800 dark:bg-slate-900 dark:text-indigo-300">
              <Sparkles className="size-3.5" />
              Built for job seekers, students & fresh graduates
            </span>
            <h1 className="mt-6 text-4xl font-black tracking-tight text-slate-950 dark:text-white sm:text-5xl lg:text-6xl">
              Tailor your resume.
              <br />
              <span className="bg-gradient-to-r from-indigo-600 to-sky-500 bg-clip-text text-transparent dark:from-indigo-400 dark:to-sky-400">
                Pass the ATS check.
              </span>
            </h1>
            <p className="mt-6 max-w-xl text-base leading-7 text-slate-600 dark:text-slate-300 sm:text-lg">
              Upload your PDF resume and paste any job description to get an instant ATS score, keyword gap analysis, and factual AI bullet rewrites — or build your first resume from scratch with our guided wizard.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link to="/signup" className="rf-btn-primary px-6 py-3 text-base">
                Start free now
                <ArrowRight className="size-4" />
              </Link>
              <Link to="/pricing" className="rf-btn-secondary px-6 py-3 text-base">
                View plans
              </Link>
            </div>
            <div className="mt-6 flex flex-wrap items-center gap-5 text-xs font-medium text-slate-500 dark:text-slate-400">
              <span className="flex items-center gap-1.5">
                <Shield className="size-4 text-emerald-600 dark:text-emerald-400" />
                AES-256 encrypted at rest
              </span>
              <span className="flex items-center gap-1.5">
                <CheckCircle2 className="size-4 text-indigo-600 dark:text-indigo-400" />
                ATS scores are estimates, not hiring guarantees
              </span>
            </div>
          </div>

          <div className="rf-card p-6 shadow-xl shadow-indigo-500/10 sm:p-8">
            <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-100 pb-6 dark:border-slate-800">
              <div>
                <p className="text-xs font-semibold uppercase tracking-wider text-indigo-600 dark:text-indigo-400">
                  Sample ATS Simulation
                </p>
                <h2 className="mt-1 text-xl font-bold text-slate-900 dark:text-white">Junior Backend Developer</h2>
                <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                  50% Keywords · 25% Formatting · 25% Completeness
                </p>
              </div>
              <ScoreGauge score={84} size={108} />
            </div>

            <div className="mt-6 space-y-4">
              <div>
                <div className="mb-1.5 flex justify-between text-xs font-semibold">
                  <span className="text-slate-600 dark:text-slate-300">Keyword & Skill Match</span>
                  <span className="text-emerald-600 dark:text-emerald-400">86%</span>
                </div>
                <div className="h-2 overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
                  <div className="h-full w-[86%] rounded-full bg-indigo-600 dark:bg-indigo-400" />
                </div>
              </div>
              <div className="grid grid-cols-2 gap-3 text-xs">
                <div className="rounded-xl bg-emerald-50 p-3 dark:bg-emerald-950/40">
                  <p className="font-semibold text-emerald-800 dark:text-emerald-300">Matched Keywords</p>
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    {['Python', 'FastAPI', 'PostgreSQL', 'Docker'].map((k) => (
                      <span
                        key={k}
                        className="rounded-full bg-white px-2.5 py-0.5 font-medium text-emerald-700 shadow-sm dark:bg-emerald-900/60 dark:text-emerald-200"
                      >
                        {k}
                      </span>
                    ))}
                  </div>
                </div>
                <div className="rounded-xl bg-rose-50 p-3 dark:bg-rose-950/40">
                  <p className="font-semibold text-rose-800 dark:text-rose-300">Missing Keywords</p>
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    {['Redis', 'CI/CD'].map((k) => (
                      <span
                        key={k}
                        className="rounded-full bg-white px-2.5 py-0.5 font-medium text-rose-700 shadow-sm dark:bg-rose-900/60 dark:text-rose-200"
                      >
                        {k}
                      </span>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section id="features" className="mx-auto max-w-7xl px-4 py-16 sm:px-8">
        <div className="max-w-2xl">
          <p className="text-sm font-semibold text-indigo-600 dark:text-indigo-400">Core capabilities</p>
          <h2 className="mt-2 text-3xl font-black tracking-tight text-slate-900 dark:text-white">
            Two powerful workflows in one calm workspace.
          </h2>
        </div>
        <div className="mt-10 grid gap-6 md:grid-cols-3">
          {features.map((f) => {
            const Icon = f.icon
            return (
              <article key={f.title} className="rf-card p-6 transition hover:-translate-y-0.5 hover:shadow-md">
                <span className="grid size-11 place-items-center rounded-xl bg-indigo-50 text-indigo-600 dark:bg-indigo-950 dark:text-indigo-400">
                  <Icon className="size-5" />
                </span>
                <h3 className="mt-5 text-lg font-bold text-slate-900 dark:text-white">{f.title}</h3>
                <p className="mt-2 text-sm leading-6 text-slate-600 dark:text-slate-300">{f.desc}</p>
              </article>
            )
          })}
        </div>
      </section>

      <section id="how-it-works" className="border-t border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-950">
        <div className="mx-auto max-w-7xl px-4 py-16 sm:px-8">
          <h2 className="text-3xl font-black tracking-tight text-slate-900 dark:text-white">How ResumeFit works</h2>
          <ol className="mt-8 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
            {[
              ['Upload or Build', 'Upload a PDF resume (up to 5 MB) or create one using our 8-step beginner wizard.'],
              ['Paste Job Description', 'Auto-extract skills and customize the target keyword checklist.'],
              ['Simulate & Rewrite', 'Review your 0–100 score breakdown and rewrite bullets side by side without invented facts.'],
              ['Export Clean PDF', 'Download an ATS-Safe or Designed PDF ready for applications.'],
            ].map(([title, desc], idx) => (
              <li key={title} className="rf-card p-5">
                <span className="grid size-8 place-items-center rounded-full bg-indigo-600 text-xs font-bold text-white">
                  0{idx + 1}
                </span>
                <h3 className="mt-4 font-bold text-slate-900 dark:text-white">{title}</h3>
                <p className="mt-1.5 text-sm text-slate-600 dark:text-slate-400">{desc}</p>
              </li>
            ))}
          </ol>
        </div>
      </section>
    </PageLayout>
  )
}
