import { useState, useCallback } from 'react'
import { useDropzone, type FileRejection } from 'react-dropzone'
import { Upload, FileText, AlertCircle, Loader2 } from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import { documentsApi } from '../../api/client'
import { useDocumentStore } from '../../stores/documentStore'

const MAX_PDF_SIZE_MB = 200
const MAX_BYTES = MAX_PDF_SIZE_MB * 1024 * 1024

export function DocumentUploader() {
  const navigate = useNavigate()
  const [error, setError] = useState<string | null>(null)
  const { isUploading, uploadProgress, setIsUploading, setUploadProgress } = useDocumentStore()

  const uploadFile = useCallback(
    async (file: File) => {
      setError(null)
      setIsUploading(true)
      setUploadProgress(0)

      try {
        const form = new FormData()
        form.append('file', file)

        const doc = await new Promise<Awaited<ReturnType<typeof documentsApi.upload>>>(
          (resolve, reject) => {
            const xhr = new XMLHttpRequest()
            xhr.upload.onprogress = (e) => {
              if (e.lengthComputable) {
                setUploadProgress(Math.round((e.loaded / e.total) * 100))
              }
            }
            xhr.onload = () => {
              if (xhr.status >= 200 && xhr.status < 300) {
                resolve(JSON.parse(xhr.responseText))
              } else {
                try {
                  const err = JSON.parse(xhr.responseText) as { detail?: string }
                  reject(new Error(err.detail ?? `Upload failed: ${xhr.status}`))
                } catch {
                  reject(new Error(`Upload failed: ${xhr.status}`))
                }
              }
            }
            xhr.onerror = () => reject(new Error('Network error during upload'))
            xhr.open('POST', '/api/documents/upload')
            xhr.send(form)
          },
        )

        navigate(`/workspace/${doc.id}`)
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Upload failed')
      } finally {
        setIsUploading(false)
        setUploadProgress(0)
      }
    },
    [navigate, setIsUploading, setUploadProgress],
  )

  const onDrop = useCallback(
    (acceptedFiles: File[], rejectedFiles: FileRejection[]) => {
      if (rejectedFiles.length > 0) {
        const firstError = rejectedFiles[0].errors[0]
        setError(
          firstError.code === 'file-too-large'
            ? `File too large. Maximum size is ${MAX_PDF_SIZE_MB}MB.`
            : firstError.message,
        )
        return
      }
      if (acceptedFiles[0]) {
        void uploadFile(acceptedFiles[0])
      }
    },
    [uploadFile],
  )

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { 'application/pdf': ['.pdf'] },
    maxSize: MAX_BYTES,
    multiple: false,
    disabled: isUploading,
  })

  return (
    <div className="flex flex-col items-center justify-center h-full gap-6 p-8">
      <div className="w-full max-w-lg">
        <div
          {...getRootProps()}
          className={`relative border-2 border-dashed rounded-xl p-12 text-center transition-all cursor-pointer ${
            isDragActive
              ? 'border-brand-500 bg-brand-500/10'
              : isUploading
                ? 'border-surface-border bg-surface-overlay cursor-not-allowed'
                : 'border-surface-border hover:border-brand-500/50 hover:bg-surface-overlay'
          }`}
        >
          <input {...getInputProps()} aria-label="Upload PDF file" />

          {isUploading ? (
            <div className="flex flex-col items-center gap-3">
              <Loader2 className="w-12 h-12 text-brand-500 animate-spin" />
              <p className="text-white font-medium">Uploading...</p>
              <div className="w-48 bg-surface-border rounded-full h-2">
                <div
                  className="bg-brand-500 h-2 rounded-full transition-all duration-300"
                  style={{ width: `${uploadProgress}%` }}
                />
              </div>
              <p className="text-gray-400 text-sm">{uploadProgress}%</p>
            </div>
          ) : (
            <div className="flex flex-col items-center gap-3">
              {isDragActive ? (
                <FileText className="w-12 h-12 text-brand-500" />
              ) : (
                <Upload className="w-12 h-12 text-gray-500" />
              )}
              <div>
                <p className="text-white font-medium">
                  {isDragActive ? 'Drop your PDF here' : 'Drop a PDF or click to browse'}
                </p>
                <p className="text-gray-400 text-sm mt-1">
                  Maximum size: {MAX_PDF_SIZE_MB}MB · PDF only
                </p>
              </div>
            </div>
          )}
        </div>

        {error && (
          <div className="mt-3 flex items-center gap-2 text-severity-critical text-sm">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}
      </div>
    </div>
  )
}
