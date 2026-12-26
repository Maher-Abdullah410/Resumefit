export function ScoreGauge({ score = 0, size = 128 }) {
  const clamped = Math.max(0, Math.min(100, Number(score) || 0))
  const stroke = 10
  const radius = (size - stroke) / 2
  const circumference = 2 * Math.PI * radius
  const offset = circumference - (clamped / 100) * circumference

  let color = '#E11D48' // Weak < 50 (Rose)
  let label = 'Weak'
  let badgeClass = 'bg-rose-50 text-rose-700 dark:bg-rose-950/60 dark:text-rose-300'
  if (clamped >= 80) {
    color = '#059669' // Strong 80+ (Emerald)
    label = 'Strong'
    badgeClass = 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300'
  } else if (clamped >= 50) {
    color = '#D97706' // Needs improvement 50-79 (Amber)
    label = 'Needs improvement'
    badgeClass = 'bg-amber-50 text-amber-700 dark:bg-amber-950/60 dark:text-amber-300'
  }

  return (
    <div className="flex flex-col items-center">
      <div className="relative" style={{ width: size, height: size }}>
        <svg width={size} height={size} className="-rotate-90" aria-label={`ATS score ${clamped} out of 100`}>
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="none"
            stroke="currentColor"
            strokeWidth={stroke}
            className="text-slate-200 dark:text-slate-800"
          />
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="none"
            stroke={color}
            strokeWidth={stroke}
            strokeDasharray={circumference}
            strokeDashoffset={offset}
            strokeLinecap="round"
            className="transition-all duration-500"
          />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className="text-3xl font-black tracking-tight text-slate-900 dark:text-white">{clamped}</span>
          <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">/ 100</span>
        </div>
      </div>
      <span className={`mt-2 rounded-full px-2.5 py-0.5 text-xs font-semibold ${badgeClass}`}>{label}</span>
    </div>
  )
}
