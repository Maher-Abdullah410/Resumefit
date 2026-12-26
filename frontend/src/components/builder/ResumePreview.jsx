export function ResumePreview({ title, template, includePhoto, photoUrl, cropShape, sections }) {
  const p = sections?.personal_info || {}
  const summary = sections?.summary || ''
  const education = sections?.education || []
  const projects = sections?.projects || []
  const experience = sections?.experience || []
  const skills = sections?.skills || {}
  const opt = sections?.optional_sections || {}

  const isModern = template === 'modern'
  const isClassic = template === 'classic'
  const isAtsSafe = template === 'ats_safe'

  const headingCls = isModern
    ? 'border-b border-indigo-200 pb-1 text-xs font-bold uppercase tracking-wider text-indigo-700'
    : isClassic
      ? 'border-b border-slate-300 pb-1 text-xs font-bold uppercase tracking-wider text-slate-900'
      : 'text-xs font-bold uppercase tracking-wider text-slate-900'

  const contactItems = [p.email, p.phone, p.city, p.linkedin, p.github, p.portfolio].filter(Boolean)

  return (
    <div
      className={`rounded-2xl border border-slate-200 bg-white p-6 text-slate-900 shadow-sm ${
        isModern ? 'border-t-4 border-t-indigo-600' : ''
      }`}
    >
      <div className="flex items-start justify-between gap-4">
        <div>
          <h2 className={`text-xl font-black ${isModern ? 'text-indigo-700' : 'text-slate-950'}`}>
            {p.full_name || title || 'Your Full Name'}
          </h2>
          {contactItems.length > 0 && (
            <p className="mt-1 text-xs text-slate-600">{contactItems.join(' | ')}</p>
          )}
        </div>
        {!isAtsSafe && includePhoto && photoUrl && (
          <img
            src={photoUrl}
            alt="Profile"
            className={`size-16 shrink-0 border border-slate-200 object-cover ${
              cropShape === 'circle' ? 'rounded-full' : 'rounded-lg'
            }`}
          />
        )}
      </div>

      {summary && (
        <section className="mt-4">
          <h3 className={headingCls}>Summary</h3>
          <p className="mt-1.5 text-xs leading-5 text-slate-700">{summary}</p>
        </section>
      )}

      {education.length > 0 && (
        <section className="mt-4">
          <h3 className={headingCls}>Education</h3>
          <div className="mt-1.5 space-y-2">
            {education.map((ed, idx) => (
              <div key={idx} className="text-xs">
                <p className="font-bold text-slate-900">
                  {[ed.degree, ed.institution, ed.graduation_date].filter(Boolean).join(' — ')}
                </p>
                {(ed.cgpa || ed.coursework) && (
                  <p className="text-slate-600">
                    {[ed.cgpa ? `CGPA: ${ed.cgpa}` : '', ed.coursework ? `Coursework: ${ed.coursework}` : '']
                      .filter(Boolean)
                      .join(' · ')}
                  </p>
                )}
              </div>
            ))}
          </div>
        </section>
      )}

      {projects.length > 0 && (
        <section className="mt-4">
          <h3 className={headingCls}>Projects</h3>
          <div className="mt-1.5 space-y-2.5">
            {projects.map((proj, idx) => (
              <div key={idx} className="text-xs">
                <p className="font-bold text-slate-900">
                  {[proj.name, proj.tech_stack, proj.link].filter(Boolean).join(' | ')}
                </p>
                <ul className="mt-1 list-disc space-y-0.5 pl-4 text-slate-700">
                  {(proj.bullets || []).filter(Boolean).map((b, bi) => (
                    <li key={bi}>{b}</li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </section>
      )}

      {experience.length > 0 && (
        <section className="mt-4">
          <h3 className={headingCls}>Experience</h3>
          <div className="mt-1.5 space-y-2.5">
            {experience.map((exp, idx) => (
              <div key={idx} className="text-xs">
                <p className="font-bold text-slate-900">
                  {[exp.role, exp.organization, exp.dates].filter(Boolean).join(' | ')}
                </p>
                <ul className="mt-1 list-disc space-y-0.5 pl-4 text-slate-700">
                  {(exp.bullets || []).filter(Boolean).map((b, bi) => (
                    <li key={bi}>{b}</li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </section>
      )}

      {Object.values(skills).some((arr) => Array.isArray(arr) && arr.length > 0) && (
        <section className="mt-4">
          <h3 className={headingCls}>Skills</h3>
          <div className="mt-1.5 space-y-1 text-xs text-slate-700">
            {Object.entries(skills).map(([cat, list]) =>
              list?.length ? (
                <p key={cat}>
                  <span className="font-semibold capitalize">{cat.replace('_', ' ')}: </span>
                  {list.join(', ')}
                </p>
              ) : null
            )}
          </div>
        </section>
      )}

      {['certifications', 'achievements', 'extracurriculars'].map((k) =>
        opt[k]?.length ? (
          <section key={k} className="mt-4">
            <h3 className={headingCls}>{k}</h3>
            <ul className="mt-1 list-disc space-y-0.5 pl-4 text-xs text-slate-700">
              {opt[k].map((v, vi) => (
                <li key={vi}>{v}</li>
              ))}
            </ul>
          </section>
        ) : null
      )}

      {opt.references_enabled && opt.references?.length > 0 && (
        <section className="mt-4">
          <h3 className={headingCls}>References</h3>
          <ul className="mt-1 list-disc space-y-0.5 pl-4 text-xs text-slate-700">
            {opt.references.map((r, ri) => (
              <li key={ri}>{r}</li>
            ))}
          </ul>
        </section>
      )}
    </div>
  )
}
