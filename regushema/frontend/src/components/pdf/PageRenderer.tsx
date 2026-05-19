import { useEffect, useRef, useState } from 'react'
import type { PDFPageProxy } from 'pdfjs-dist'
import { BoundingBoxOverlay } from './BoundingBoxOverlay'
import type { Violation } from '../../types/violation'

interface PageDimensions {
  width: number
  height: number
  pdfWidth: number
  pdfHeight: number
}

interface Props {
  page: PDFPageProxy
  pageNumber: number
  activeViolation: Violation | null
  onDimensionsReady: (pageNumber: number, dims: PageDimensions) => void
  containerRef: React.RefObject<HTMLDivElement>
}

const SCALE = 1.5

export function PageRenderer({ page, pageNumber, activeViolation, onDimensionsReady, containerRef }: Props) {
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const [dims, setDims] = useState<PageDimensions | null>(null)
  const renderTask = useRef<ReturnType<PDFPageProxy['render']> | null>(null)

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return

    const viewport = page.getViewport({ scale: SCALE })
    canvas.width = viewport.width
    canvas.height = viewport.height

    const pdfViewport = page.getViewport({ scale: 1 })
    const pageDims: PageDimensions = {
      width: viewport.width,
      height: viewport.height,
      pdfWidth: pdfViewport.width,
      pdfHeight: pdfViewport.height,
    }
    setDims(pageDims)
    onDimensionsReady(pageNumber, pageDims)

    const ctx = canvas.getContext('2d')
    if (!ctx) return

    if (renderTask.current) {
      renderTask.current.cancel()
    }

    renderTask.current = page.render({ canvasContext: ctx, viewport })

    renderTask.current.promise.catch((err: unknown) => {
      if (err instanceof Error && err.name !== 'RenderingCancelledException') {
        console.error('Page render error:', err)
      }
    })

    return () => {
      if (renderTask.current) {
        renderTask.current.cancel()
      }
    }
  }, [page, pageNumber, onDimensionsReady])

  const showOverlay =
    activeViolation &&
    activeViolation.bbox?.page === pageNumber &&
    dims

  return (
    <div
      ref={containerRef}
      className="relative mb-4 shadow-xl"
      style={{ width: dims?.width ?? 'auto' }}
    >
      <canvas ref={canvasRef} className="block bg-white" />
      {showOverlay && dims && (
        <BoundingBoxOverlay
          violation={activeViolation}
          pageWidth={dims.width}
          pageHeight={dims.height}
          pdfWidth={dims.pdfWidth}
          pdfHeight={dims.pdfHeight}
        />
      )}
      <div className="absolute bottom-2 right-2 bg-black/50 text-white text-xs px-1.5 py-0.5 rounded font-mono">
        {pageNumber}
      </div>
    </div>
  )
}
