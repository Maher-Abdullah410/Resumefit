import { AlertCircle, Trash2, Upload } from 'lucide-react'
import { useState } from 'react'

export function PhotoControl({
  includePhoto,
  onToggle,
  cropShape,
  onCropChange,
  photoUrl,
  onUploadFile,
  onDeletePhoto,
  uploading,
}) {
  const [localError, setLocalError] = useState('')

  const handleSelect = async (file) => {
    if (!file) return
    setLocalError('')
    if (!['image/jpeg', 'image/png'].includes(file.type)) {
      setLocalError('Only JPG and PNG images are allowed.')
      return
    }
    if (file.size > 2 * 1024 * 1024) {
      setLocalError('Profile photo must be 2 MB or smaller.')
      return
    }
    // Client-side center crop onto canvas before uploading
    const img = new Image()
    const objUrl = URL.createObjectURL(file)
    img.onload = async () => {
      try {
        const side = Math.min(img.width, img.height)
        const canvas = document.createElement('canvas')
        canvas.width = 320
        canvas.height = 320
        const ctx = canvas.getContext('2d')
        ctx.drawImage(
          img,
          (img.width - side) / 2,
          (img.height - side) / 2,
          side,
          side,
          0,
          0,
          320,
          320
        )
        const blob = await new Promise((resolve) =>
          canvas.toBlob(resolve, file.type === 'image/png' ? 'image/png' : 'image/jpeg', 0.92)
        )
        const croppedFile = new File([blob], file.name, { type: blob.type })
        await onUploadFile(croppedFile, cropShape)
      } finally {
        URL.revokeObjectURL(objUrl)
      }
    }
    img.onerror = () => {
      URL.revokeObjectURL(objUrl)
      setLocalError('Could not read selected image.')
    }
    img.src = objUrl
  }

  return (
    <div className="rounded-xl border border-slate-200 p-4 dark:border-slate-800 dark:bg-slate-950/50">
      <label className="flex cursor-pointer items-center justify-between gap-3">
        <div>
          <p className="text-sm font-bold text-slate-900 dark:text-white">Include profile photo (Optional)</p>
          <p className="text-xs text-slate-500">Off by default · Used only in Classic/Modern Designed PDFs</p>
        </div>
        <input
          type="checkbox"
          checked={includePhoto}
          onChange={(e) => onToggle(e.target.checked)}
          className="size-4 rounded border-slate-300 text-indigo-600"
        />
      </label>

      {includePhoto && (
        <div className="mt-4 space-y-3 border-t border-slate-200 pt-4 dark:border-slate-800">
          <div className="flex items-start gap-2 rounded-lg bg-amber-50 p-3 text-xs text-amber-900 dark:bg-amber-950/50 dark:text-amber-200">
            <AlertCircle className="mt-0.5 size-4 shrink-0" />
            <span>
              Many ATS systems and employers (especially in the US/UK/EU) prefer resumes without photos. Use a photo only if it is expected for your target job or region.
            </span>
          </div>

          {localError && <p className="text-xs text-rose-600">{localError}</p>}

          <div className="flex flex-wrap items-center gap-4">
            {photoUrl && (
              <img
                src={photoUrl}
                alt="Cropped preview"
                className={`size-16 border border-slate-300 object-cover ${
                  cropShape === 'circle' ? 'rounded-full' : 'rounded-lg'
                }`}
              />
            )}

            <div className="flex items-center gap-2 text-xs">
              <span className="font-medium text-slate-600 dark:text-slate-300">Crop:</span>
              <button
                type="button"
                onClick={() => onCropChange('circle')}
                className={`rounded-lg px-2.5 py-1 font-semibold ${
                  cropShape === 'circle'
                    ? 'bg-indigo-600 text-white'
                    : 'bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300'
                }`}
              >
                Circle
              </button>
              <button
                type="button"
                onClick={() => onCropChange('square')}
                className={`rounded-lg px-2.5 py-1 font-semibold ${
                  cropShape === 'square'
                    ? 'bg-indigo-600 text-white'
                    : 'bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300'
                }`}
              >
                Square
              </button>
            </div>

            <label className="rf-btn-secondary cursor-pointer px-3 py-1.5 text-xs">
              <Upload className="size-3.5" />
              {uploading ? 'Uploading…' : 'Upload JPG/PNG'}
              <input
                type="file"
                accept="image/jpeg,image/png,.jpg,.jpeg,.png"
                className="sr-only"
                onChange={(e) => handleSelect(e.target.files?.[0])}
              />
            </label>

            {photoUrl && (
              <button type="button" onClick={onDeletePhoto} className="rf-btn-secondary px-3 py-1.5 text-xs text-rose-600">
                <Trash2 className="size-3.5" /> Remove
              </button>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
