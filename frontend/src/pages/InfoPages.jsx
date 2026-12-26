import { useState } from 'react'
import { PageLayout } from '../components/SiteLayout.jsx'

const PAGES = {
  about: {
    title: 'About ResumeFit',
    body: [
      'ResumeFit is a final-year Software Engineering Technology project built at Punjab Tianjin University of Technology (PTUT).',
      'It combines a deterministic ATS simulator (50% keywords with stemming & synonyms, 25% formatting, 25% section completeness), factual Gemini AI rewriting via LangChain, and an 8-step Beginner Resume Builder for students and fresh graduates.',
      'All scores are informational preparation estimates — not automated hiring decisions.',
    ],
  },
  privacy: {
    title: 'Privacy Policy & Data Protection',
    body: [
      'ResumeFit encrypts stored resume text, uploaded profile photos, 2FA secrets, and manual payment proofs at rest using AES-256-GCM.',
      'To maintain scoring quality and handle support tickets, authorized administrators may view masked score metrics (name, email, phone, and links hidden). Unmasking resume text requires an explicit support reason and is recorded in an immutable audit log.',
      'You can permanently delete your account and all resumes, photos, and analyses anytime from Profile Settings. Payment records required for legal accounting are anonymized.',
    ],
  },
  terms: {
    title: 'Terms of Service',
    body: [
      'ResumeFit is provided for educational and career preparation purposes.',
      'Subscription billing operates strictly in Test Mode (no real money is charged).',
      'Users are responsible for reviewing AI-assisted rewrites before submitting applications; ResumeFit prompts and post-checks forbid inventing credentials or experience.',
    ],
  },
}

export function InfoPage({ page }) {
  const item = PAGES[page] || PAGES.about
  return (
    <PageLayout>
      <div className="mx-auto max-w-3xl px-4 py-14 sm:px-8">
        <div className="rf-card p-8">
          <h1 className="text-3xl font-black tracking-tight text-slate-900 dark:text-white">{item.title}</h1>
          <div className="mt-6 space-y-4 text-sm leading-7 text-slate-600 dark:text-slate-300">
            {item.body.map((p) => (
              <p key={p}>{p}</p>
            ))}
          </div>
        </div>
      </div>
    </PageLayout>
  )
}

export function ContactPage() {
  const [sent, setSent] = useState(false)
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [message, setMessage] = useState('')

  const submit = (e) => {
    e.preventDefault()
    setSent(true)
  }

  return (
    <PageLayout>
      <div className="mx-auto max-w-2xl px-4 py-14 sm:px-8">
        <div className="rf-card p-8">
          <h1 className="text-3xl font-black tracking-tight text-slate-900 dark:text-white">Contact Support</h1>
          <p className="mt-2 text-sm text-slate-600 dark:text-slate-400">
            Have feedback or need help with a resume score? Send us a message.
          </p>
          {sent ? (
            <div className="mt-6 rounded-xl bg-emerald-50 p-4 text-sm font-medium text-emerald-800 dark:bg-emerald-950/50 dark:text-emerald-300">
              Message recorded. Thank you for reaching out to the ResumeFit team.
            </div>
          ) : (
            <form onSubmit={submit} className="mt-6 space-y-4">
              <div>
                <label className="mb-1 block text-sm font-medium">Name</label>
                <input required className="rf-input" value={name} onChange={(e) => setName(e.target.value)} />
              </div>
              <div>
                <label className="mb-1 block text-sm font-medium">Email</label>
                <input type="email" required className="rf-input" value={email} onChange={(e) => setEmail(e.target.value)} />
              </div>
              <div>
                <label className="mb-1 block text-sm font-medium">Message</label>
                <textarea rows={4} required className="rf-input" value={message} onChange={(e) => setMessage(e.target.value)} />
              </div>
              <button type="submit" className="rf-btn-primary">Send message</button>
            </form>
          )}
        </div>
      </div>
    </PageLayout>
  )
}
