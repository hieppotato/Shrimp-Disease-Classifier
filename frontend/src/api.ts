export interface PredictionResponse {
  predicted_class: string
  confidence: number
  probabilities: Record<string, number>
  low_confidence: boolean
  model_version: string
  image?: {
    format: string
    original_width: number
    original_height: number
  }
}

function apiBaseUrl(): string {
  const configured = import.meta.env.VITE_API_URL?.trim()
  if (!configured) {
    throw new Error('Thiếu cấu hình VITE_API_URL.')
  }
  return configured.replace(/\/$/, '')
}

function isPredictionResponse(value: unknown): value is PredictionResponse {
  if (!value || typeof value !== 'object') return false
  const item = value as Partial<PredictionResponse>
  return (
    typeof item.predicted_class === 'string' &&
    typeof item.confidence === 'number' &&
    typeof item.low_confidence === 'boolean' &&
    typeof item.model_version === 'string' &&
    !!item.probabilities &&
    typeof item.probabilities === 'object' &&
    Object.keys(item.probabilities).length === 4 &&
    Object.values(item.probabilities).every((probability) => typeof probability === 'number')
  )
}

export async function analyzeImage(file: File, signal?: AbortSignal): Promise<PredictionResponse> {
  const form = new FormData()
  form.append('file', file)
  const response = await fetch(`${apiBaseUrl()}/predict`, {
    method: 'POST',
    body: form,
    signal,
  })
  if (!response.ok) {
    let detail = `Máy chủ trả về lỗi ${response.status}.`
    try {
      const payload = (await response.json()) as { detail?: string }
      if (payload.detail) detail = payload.detail
    } catch {
      // Keep the status-based message when the body is not JSON.
    }
    throw new Error(detail)
  }
  const payload: unknown = await response.json()
  if (!isPredictionResponse(payload)) {
    throw new Error('Phản hồi từ máy chủ không đúng định dạng.')
  }
  return payload
}
