import { useEffect, useRef, useState, useCallback } from 'react'
import { Loader2, AlertCircle } from 'lucide-react'
import type { PDFDocumentProxy, PDFPageProxy } from 'pdfjs-dist'
import { PageRenderer } from './PageRenderer'
import type { Violation } from '../../types/violation'

import * as pdfjsLib from 'pdfjs-dist'
import pdfWorkerUrl from 'pdfjs-dist/build/pdf.worker.min.mjs?url'
pdfjsLib.GlobalWorkerOptions.workerSrc = pdfWorkerUrl

interface PageDimensions {
  width: number
  height: number
  pdfWidth: number
  pdfHeight: number
}

interface Props {
  documentId: string
  fileUrl: string
  activeViolation: Violation | null
}

export function PDFViewer({ documentId: _documentId, fileUrl, activeViolation }: Props) {
  const [pdfDoc, setPdfDoc] = useState<PDFDocumentProxy | null>(null)
  const [pages, setPages] = useState<PDFPageProxy[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [, setPageDims] = useState<Map<number, PageDimensions>>(new Map())
  const pageContainerRefs = useRef<Map<number, HTMLDivElement>>(new Map())
  const scrollContainerRef = useRef<HTMLDivElement>(null)
  const prevActiveViolationRef = useRef<string | null>(null)

  useEffect(() => {
    if (!fileUrl) return

    setLoading(true)
    setError(null)

    let cancelled = false

    const loadPdf = async () => {
      try {
        const doc = await pdfjsLib.getDocument(fileUrl).promise
        if (cancelled) return
        setPdfDoc(doc)

        const pagePromises: Promise<PDFPageProxy>[] = []
        for (let i = 1; i <= doc.numPages; i++) {
          pagePromises.push(doc.getPage(i))
        }
        const loadedPages = await Promise.all(pagePromises)
        if (cancelled) return
        setPages(loadedPages)
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : 'Failed to load PDF')
        }
      } finally {
        if (!cancelled) setLoading(false)
      }
    }

    void loadPdf()

    return () => {
      cancelled = true
      pdfDoc?.destroy().catch(() => {/* ignore */})
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [fileUrl])

  // Auto-scroll when active violation changes
  useEffect(() => {
    if (!activeViolation) return
    if (prevActiveViolationRef.current === activeViolation.id) return
    prevActiveViolationRef.current = activeViolation.id

    const pageNum = activeViolation.bbox?.page ?? activeViolation.page_number
    const container = pageContainerRefs.current.get(pageNum)
    if (container) {
      container.scrollIntoView({ behavior: 'smooth', block: 'center' })
    }
  }, [activeViolation])

  const handleDimensionsReady = useCallback(
    (pageNumber: number, dims: PageDimensions) => {
      setPageDims((prev) => {
        const next = new Map(prev)
        next.set(pageNumber, dims)
        return next
      })
    },
    [],
  )

  const registerPageRef = useCallback((pageNum: number) => (el: HTMLDivElement | null) => {
    if (el) pageContainerRefs.current.set(pageNum, el)
    else pageContainerRefs.current.delete(pageNum)
  }, [])

  if (loading) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="flex flex-col items-center gap-3 text-gray-400">
          <Loader2 className="w-8 h-8 animate-spin text-brand-400" />
          <p className="text-sm">Loading PDF...</p>
        </div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="flex flex-col items-center gap-3 text-severity-critical">
          <AlertCircle className="w-8 h-8" />
          <p className="text-sm">{error}</p>
        </div>
      </div>
    )
  }

  return (
    <div
      ref={scrollContainerRef}
      className="h-full overflow-y-auto overflow-x-auto bg-gray-700 p-6"
      aria-label="PDF document viewer"
    >
      <div className="flex flex-col items-center gap-0">
        {pages.map((page, idx) => {
          const pageNumber = idx + 1
          const isActivePage =
            activeViolation &&
            (activeViolation.bbox?.page ?? activeViolation.page_number) === pageNumber

          return (
            <div
              key={pageNumber}
              ref={registerPageRef(pageNumber)}
              className={`transition-all duration-300 ${isActivePage ? 'ring-2 ring-brand-500/50' : ''}`}
            >
              <PageRenderer
                page={page}
                pageNumber={pageNumber}
                activeViolation={isActivePage ? activeViolation : null}
                onDimensionsReady={handleDimensionsReady}
                containerRef={{ current: pageContainerRefs.current.get(pageNumber) ?? null }}
              />
            </div>
          )
        })}
      </div>
    </div>
  )
}
