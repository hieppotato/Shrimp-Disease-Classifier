import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import App from './App'

const successPayload = {
  predicted_class: 'Healthy',
  confidence: 0.54,
  probabilities: { BG: 0.12, Healthy: 0.54, WSSV: 0.2, WSSV_BG: 0.14 },
  low_confidence: true,
  model_version: '1.0.0',
}

function imageFile(name = 'shrimp.jpg', type = 'image/jpeg', size = 12) {
  return new File([new Uint8Array(size)], name, { type })
}

async function chooseValidImage() {
  const user = userEvent.setup()
  await user.upload(screen.getByLabelText('Chọn ảnh tôm'), imageFile())
  return user
}

afterEach(() => vi.unstubAllGlobals())

describe('Shrimp classifier UI', () => {
  it('renders the initial upload state and disclaimer', () => {
    render(<App />)
    expect(screen.getByText('Kéo và thả ảnh vào đây')).toBeInTheDocument()
    expect(screen.getByText(/kết quả tham khảo, không thay thế chẩn đoán chuyên môn/i)).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Phân tích ảnh' })).not.toBeInTheDocument()
  })

  it('rejects an invalid file before calling the API', async () => {
    const fetchMock = vi.fn()
    vi.stubGlobal('fetch', fetchMock)
    render(<App />)
    const user = userEvent.setup({ applyAccept: false })
    await user.upload(screen.getByLabelText('Chọn ảnh tôm'), imageFile('notes.txt', 'text/plain'))
    expect(await screen.findByRole('alert')).toHaveTextContent('Chỉ chấp nhận ảnh JPG, JPEG hoặc PNG.')
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('shows loading while the API request is pending', async () => {
    let resolveRequest!: (value: Response) => void
    vi.stubGlobal('fetch', vi.fn(() => new Promise<Response>((resolve) => { resolveRequest = resolve })))
    render(<App />)
    const user = await chooseValidImage()
    await user.click(screen.getByRole('button', { name: 'Phân tích ảnh' }))
    expect(screen.getByRole('progressbar', { name: 'Đang phân tích ảnh' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Đang phân tích…' })).toBeDisabled()
    resolveRequest(new Response(JSON.stringify(successPayload), { status: 200, headers: { 'Content-Type': 'application/json' } }))
    await waitFor(() => expect(screen.queryByRole('progressbar')).not.toBeInTheDocument())
  })

  it('renders prediction, all probabilities and low-confidence warning', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(
      new Response(JSON.stringify(successPayload), { status: 200, headers: { 'Content-Type': 'application/json' } }),
    ))
    render(<App />)
    const user = await chooseValidImage()
    await user.click(screen.getByRole('button', { name: 'Phân tích ảnh' }))
    expect((await screen.findAllByText('Healthy')).length).toBeGreaterThanOrEqual(1)
    expect(screen.getByText('Độ tin cậy 54.0%')).toBeInTheDocument()
    expect(screen.getAllByRole('meter')).toHaveLength(4)
    expect(screen.getByText(/Độ tin cậy thấp/)).toBeInTheDocument()
  })

  it('shows a server error without leaving a stale result', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ detail: 'Model is not ready' }), { status: 503, headers: { 'Content-Type': 'application/json' } }),
    ))
    render(<App />)
    const user = await chooseValidImage()
    await user.click(screen.getByRole('button', { name: 'Phân tích ảnh' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Model is not ready')
    expect(screen.queryByText('Độ tin cậy 54.0%')).not.toBeInTheDocument()
  })
})
