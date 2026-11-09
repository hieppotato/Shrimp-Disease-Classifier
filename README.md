# Shrimp disease classifier

Pipeline gồm notebook huấn luyện/đánh giá, FastAPI inference service và React UI. Split và class index chỉ lấy từ manifest đã khóa trong `artifacts/data/`.

## 1. Môi trường Python và model

Khuyến nghị Python 3.10–3.12 trong virtual environment tương thích với TensorFlow của CPU/CUDA đang dùng.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-api.txt
```

Mở `shrimp_disease_classifier.ipynb`, chọn kernel của virtual environment và chạy **Restart Kernel and Run All**. Notebook phải tạo:

```text
artifacts/model/best_model.keras
artifacts/model/model_metadata.json
artifacts/model/metrics.json
```

Không khởi động backend bằng metadata mẫu trong `contracts/`; backend chỉ đọc artifact đã export trong `artifacts/model/`.

## 2. Backend

Cho phép origin của Vite rồi chạy API:

```powershell
$env:SHRIMP_CORS_ORIGINS="http://127.0.0.1:5173"
$env:SHRIMP_MAX_UPLOAD_BYTES="10485760"
uvicorn app:app --host 127.0.0.1 --port 8000
```

Kiểm tra:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
pytest tests/test_api.py -v
```

`SHRIMP_CORS_ORIGINS` nhận danh sách origin phân tách bằng dấu phẩy. `SHRIMP_MAX_UPLOAD_BYTES` là giới hạn upload theo byte, mặc định 10 MB.

## 3. Frontend

```powershell
Set-Location frontend
Copy-Item .env.example .env.local
npm.cmd install
npm.cmd test
npm.cmd run build
npm.cmd run dev -- --host 127.0.0.1
```

Biến frontend:

- `VITE_API_URL`: base URL của FastAPI, không kèm `/predict`.
- `VITE_MAX_UPLOAD_MB`: giới hạn được kiểm tra tại trình duyệt trước khi gọi API; nên đồng bộ với giới hạn backend.

Không đưa secret vào biến `VITE_*`, vì Vite nhúng chúng vào bundle trình duyệt.

## 4. Quy trình demo

1. Xác nhận notebook Run All thành công và ba artifact model tồn tại.
2. Chạy backend, gọi `/health` và kiểm tra đúng model version/class order.
3. Chạy frontend; kéo/thả hoặc chọn JPG/JPEG/PNG.
4. Bấm **Phân tích ảnh**, quan sát lớp dự đoán, confidence và đủ bốn xác suất.
5. Kiểm tra cảnh báo với kết quả `low_confidence=true`, sau đó thử file sai định dạng và file quá lớn.
6. Luôn trình bày tuyên bố kết quả chỉ mang tính tham khảo.

## 5. End-to-end verification

Khi backend đang chạy:

```powershell
$env:VITE_API_URL="http://127.0.0.1:8000"
python scripts/e2e_api.py
```

Runner tự chọn một ảnh **original** theo từng class index trong test manifest và thêm một checkerboard PNG ngoài dữ liệu. Có thể thay ảnh ngoài dữ liệu bằng ảnh thực:

```powershell
python scripts/e2e_api.py --external-image C:\path\to\external-shrimp.jpg
```

Kết quả, latency từng request, độ đúng trên bốn ảnh có nhãn và mọi lỗi được ghi vào `artifacts/e2e/e2e_results.json`. E2E chỉ kiểm tra model đã khóa; không dùng kết quả để tuning model hoặc threshold.

## 6. Checklist phát hành

```powershell
# Manifest/backend
python -m pytest tests -v

# Frontend
Set-Location frontend
npm.cmd test
npm.cmd run build

# API thật (backend phải đang chạy)
Set-Location ..
python scripts/e2e_api.py
```

Chỉ xác nhận phát hành khi notebook Run All từ kernel sạch, backend tests, frontend tests/build và E2E report đều thành công.
