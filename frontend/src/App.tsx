import { ChangeEvent, DragEvent, useEffect, useRef, useState } from 'react'
import { analyzeImage, PredictionResponse } from './api'
import './styles.css'

const ACCEPTED_TYPES = new Set(['image/jpeg', 'image/png'])
const MAX_UPLOAD_MB = Number(import.meta.env.VITE_MAX_UPLOAD_MB ?? '10')
const MAX_UPLOAD_BYTES = MAX_UPLOAD_MB * 1024 * 1024

function percent(value: number): string {
  return `${(value * 100).toFixed(1)}%`
}

function validateFile(file: File): string | null {
  const extension = file.name.split('.').pop()?.toLowerCase()
  if (!ACCEPTED_TYPES.has(file.type) || !extension || !['jpg', 'jpeg', 'png'].includes(extension)) {
    return 'Chỉ chấp nhận ảnh JPG, JPEG hoặc PNG.'
  }
  if (file.size > MAX_UPLOAD_BYTES) {
    return `Ảnh vượt quá giới hạn ${MAX_UPLOAD_MB} MB.`
  }
  if (file.size === 0) return 'Ảnh rỗng, vui lòng chọn file khác.'
  return null
}

export default function App() {
  const [file, setFile] = useState<File | null>(null)
  const [previewUrl, setPreviewUrl] = useState<string | null>(null)
  const [result, setResult] = useState<PredictionResponse | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)
  const [dragging, setDragging] = useState(false)
  const inputRef = useRef<HTMLInputElement>(null)
  const requestRef = useRef<AbortController | null>(null)

  useEffect(() => () => requestRef.current?.abort(), [])

  function clearPreview() {
    if (previewUrl) URL.revokeObjectURL(previewUrl)
  }

  function selectFile(nextFile: File) {
    const validationError = validateFile(nextFile)
    clearPreview()
    setResult(null)
    if (validationError) {
      setFile(null)
      setPreviewUrl(null)
      setError(validationError)
      return
    }
    setError(null)
    setFile(nextFile)
    setPreviewUrl(URL.createObjectURL(nextFile))
  }

  function onInputChange(event: ChangeEvent<HTMLInputElement>) {
    const nextFile = event.target.files?.[0]
    if (nextFile) selectFile(nextFile)
    event.target.value = ''
  }

  function onDrop(event: DragEvent<HTMLDivElement>) {
    event.preventDefault()
    setDragging(false)
    const nextFile = event.dataTransfer.files?.[0]
    if (nextFile) selectFile(nextFile)
  }

  function reset() {
    requestRef.current?.abort()
    requestRef.current = null
    clearPreview()
    setFile(null)
    setPreviewUrl(null)
    setResult(null)
    setError(null)
    setLoading(false)
  }

  async function analyze() {
    if (!file || loading) return
    setLoading(true)
    setError(null)
    setResult(null)
    const controller = new AbortController()
    requestRef.current = controller
    try {
      setResult(await analyzeImage(file, controller.signal))
    } catch (caught) {
      if ((caught as Error).name !== 'AbortError') {
        setError(caught instanceof Error ? caught.message : 'Không thể phân tích ảnh.')
      }
    } finally {
      if (requestRef.current === controller) {
        requestRef.current = null
        setLoading(false)
      }
    }
  }

  return (
    <main className="app-shell">
      <header className="hero">
        <p className="eyebrow">SHRIMP HEALTH · AI SCREENING</p>
        <h1>Phân loại tình trạng bệnh tôm</h1>
        <p>Đưa ảnh tôm vào mô hình để nhận kết quả phân loại và phân bố xác suất.</p>
      </header>

      <section className="workspace" aria-labelledby="upload-heading">
        <div className="upload-panel">
          <h2 id="upload-heading">Ảnh cần phân tích</h2>
          {!file ? (
            <div
              className={`drop-zone ${dragging ? 'is-dragging' : ''}`}
              onDragEnter={(event) => { event.preventDefault(); setDragging(true) }}
              onDragOver={(event) => event.preventDefault()}
              onDragLeave={() => setDragging(false)}
              onDrop={onDrop}
            >
              <span className="upload-icon" aria-hidden="true">↥</span>
              <strong>Kéo và thả ảnh vào đây</strong>
              <span>hoặc</span>
              <button className="secondary-button" type="button" onClick={() => inputRef.current?.click()}>
                Chọn ảnh
              </button>
              <small>JPG, JPEG, PNG · tối đa {MAX_UPLOAD_MB} MB</small>
            </div>
          ) : (
            <div className="preview-card">
              <img src={previewUrl ?? ''} alt={`Ảnh xem trước: ${file.name}`} />
              <div className="file-meta">
                <strong>{file.name}</strong>
                <span>{(file.size / 1024).toFixed(1)} KB</span>
              </div>
              <div className="actions">
                <button type="button" className="primary-button" onClick={analyze} disabled={loading}>
                  {loading ? 'Đang phân tích…' : 'Phân tích ảnh'}
                </button>
                <button type="button" className="text-button" onClick={reset}>
                  {loading ? 'Hủy' : 'Chọn ảnh khác'}
                </button>
              </div>
            </div>
          )}
          <input
            ref={inputRef}
            className="visually-hidden"
            type="file"
            accept="image/jpeg,image/png,.jpg,.jpeg,.png"
            onChange={onInputChange}
            aria-label="Chọn ảnh tôm"
          />
          {loading && <div className="loading-line" role="progressbar" aria-label="Đang phân tích ảnh" />}
          {error && <div className="error-message" role="alert">{error}</div>}
        </div>

        <div className="result-panel" aria-live="polite" aria-busy={loading}>
          <h2>Kết quả</h2>
          {!result && !loading && <p className="empty-state">Kết quả sẽ xuất hiện sau khi bạn chọn và phân tích ảnh.</p>}
          {loading && <p className="empty-state">Mô hình đang xử lý ảnh…</p>}
          {result && (
            <div className="result-content">
              <div className="prediction-summary">
                <span>Lớp dự đoán</span>
                <strong>{result.predicted_class}</strong>
                <span className="confidence">Độ tin cậy {percent(result.confidence)}</span>
              </div>
              {result.low_confidence && (
                <div className="warning" role="alert">
                  Độ tin cậy thấp — nên kiểm tra thêm ảnh hoặc tham khảo chuyên gia.
                </div>
              )}
              <div className="probabilities" aria-label="Xác suất theo từng lớp">
                <h3>Phân bố xác suất</h3>
                {Object.entries(result.probabilities).map(([label, probability]) => (
                  <div className="probability-row" key={label}>
                    <div><span>{label}</span><strong>{percent(probability)}</strong></div>
                    <div className="bar-track" role="meter" aria-label={`Xác suất ${label}`} aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.round(probability * 100)}>
                      <span style={{ width: `${Math.max(0, Math.min(1, probability)) * 100}%` }} />
                    </div>
                  </div>
                ))}
              </div>
              <small className="model-version">Model {result.model_version}</small>
            </div>
          )}
        </div>
      </section>

      <footer>
        <strong>Lưu ý:</strong> kết quả tham khảo, không thay thế chẩn đoán chuyên môn.
      </footer>
    </main>
  )
}
