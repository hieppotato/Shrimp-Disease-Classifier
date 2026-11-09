# KẾ HOẠCH NHÓM: PHÂN LOẠI BỆNH TÔM TỪ ẢNH

## 1. Mục tiêu và phạm vi

### Sản phẩm cuối cùng

1. `shrimp_disease_classifier.ipynb`: chạy từ đầu đến cuối bằng **Run All** trong một lượt, từ kiểm tra dữ liệu đến huấn luyện, đánh giá, lưu và nạp lại mô hình.
2. Mô hình tốt nhất (`best_model.keras`) và metadata (`model_metadata.json`) chứa thứ tự lớp, kích thước ảnh, cách tiền xử lý, phiên bản mô hình và ngưỡng cảnh báo.
3. Backend Python/FastAPI nhận ảnh, áp dụng đúng tiền xử lý của notebook và trả về JSON dự đoán.
4. Web React cho phép kéo/thả hoặc chọn ảnh, xem ảnh preview, lớp dự đoán, độ tin cậy và xác suất của cả bốn lớp.
5. README hướng dẫn chạy notebook, backend và frontend từ máy mới.

### Dữ liệu thực tế đã kiểm tra

| Nguồn | BG | Healthy | WSSV | WSSV_BG | Tổng |
|---|---:|---:|---:|---:|---:|
| `ShrimpImages/ShrimpImages` (gốc) | 198 | 403 | 328 | 220 | 1.149 |
| `Augmented_shrimp` (gồm ảnh gốc và ảnh `aug_*`) | 500 | 500 | 500 | 500 | 2.000 |

Bài toán hiện có 4 nhãn: `BG`, `Healthy`, `WSSV`, `WSSV_BG`. Trước khi viết báo cáo, nhóm phải xác nhận ý nghĩa chuyên môn chính xác của `BG` và `WSSV_BG`; không tự diễn giải tên lớp thành chẩn đoán y khoa.

### Nhận xét về notebook tham khảo

Notebook `ydcc-shrimp-diseases-classification.ipynb` có 19 cell, dùng TensorFlow/Keras, ConvNeXtTiny, mixed precision, nhiều GPU, EDA, Grad-CAM và lưu `.keras`. Đây là nguồn tham khảo kiến trúc, không nên dùng nguyên trạng vì:

- Notebook tìm file `*.png` và `decode_png`, nhưng hai thư mục hiện tại chứa ảnh `.jpg`.
- Đường dẫn đang cố định theo Kaggle và có `assert` bắt buộc 2 GPU T4, nên không chạy được trên CPU/1 GPU.
- Pipeline augmentation ngẫu nhiên đang được dùng cả cho validation; validation/test phải hoàn toàn xác định và không augment.
- Có hai luồng chia dữ liệu khác nhau, một luồng không giữ test set cuối cùng.
- Tên file cho thấy nhiều ảnh cùng một mẫu/cá thể (`...-img-1`, `...-img-2`, `...-img-3`) và ảnh `aug_*` dẫn về ảnh gốc. Chia ngẫu nhiên theo file sẽ gây data leakage.
- Phần “adversarial training” hiện dùng nhiễu ngẫu nhiên chứ không phải FGSM thực sự, đồng thời tính `adv_loss` nhưng không cập nhật trọng số bằng loss đó. Chỉ giữ nếu nhóm triển khai và kiểm chứng đúng; baseline không phụ thuộc phần này.
- Tiền xử lý chưa nhất quán: có chỗ giữ RGB, có chỗ grayscale/CLAHE, có chỗ grayscale rồi chuyển lại RGB.
- Chưa có test dataset pipeline, classification report, confusion matrix, macro-F1, kiểm tra model sau khi reload và hợp đồng inference cho web.

## 2. Quy ước kỹ thuật chung trước khi chia việc

### Cấu trúc bàn giao đề xuất

```text
capstone/
├── data/                         # không copy thêm ảnh nếu không cần
├── notebooks/
│   └── shrimp_disease_classifier.ipynb
├── artifacts/
│   ├── best_model.keras
│   ├── model_metadata.json
│   └── metrics.json
├── backend/
│   ├── app/main.py
│   ├── app/inference.py
│   ├── requirements.txt
│   └── tests/
├── frontend/
│   ├── src/
│   └── package.json
├── requirements.txt
└── README.md
```

### Hợp đồng bắt buộc giữa bốn thành viên

- Seed duy nhất: `42` cho Python, NumPy và TensorFlow.
- Thứ tự lớp không được viết tay ở nhiều nơi; notebook sinh `model_metadata.json`, backend đọc file này.
- Hàm suy luận chuẩn nhận JPG/JPEG/PNG, sửa orientation nếu cần, chuyển RGB, resize theo metadata và áp dụng đúng preprocessing của model.
- Chia dữ liệu từ ảnh gốc theo **group ID**, không theo file độc lập. Ví dụ các file `WSSV-10-img-1/2/3.jpg` phải cùng một split. Ảnh `aug_..._WSSV-10-img-*.jpg` cũng thuộc đúng group đó.
- Tỷ lệ mục tiêu: train/validation/test = 70/15/15, stratified theo nhãn ở cấp group. Test chỉ lấy ảnh gốc và bị khóa sau khi tạo manifest.
- Chỉ dùng ảnh tăng cường trong train. Không đưa bản gốc và bản augment của cùng group sang các split khác nhau.
- Baseline ưu tiên transfer learning ổn định (ConvNeXtTiny hoặc EfficientNetB0). Huấn luyện hai pha: đóng backbone, sau đó fine-tune một phần với learning rate nhỏ.
- Chỉ chọn mô hình dựa trên validation macro-F1; test chỉ chạy một lần cho kết quả cuối.
- Metric bắt buộc: loss, accuracy, macro precision/recall/F1, per-class F1, confusion matrix. Vì dữ liệu gốc lệch lớp, không báo cáo accuracy đơn lẻ.
- Web không tuyên bố thay thế xét nghiệm/chẩn đoán chuyên môn; kết quả có độ tin cậy thấp phải hiện cảnh báo.

## 3. Phân công bốn phần cho bốn thành viên

### Thành viên 1 — Data Lead: kiểm kê, chống leakage, EDA và data pipeline

**Chịu trách nhiệm:** đọc hai nguồn ảnh, kiểm tra ảnh hỏng/trùng, phân tích tên file, sinh manifest group-aware, EDA và các cell nạp dữ liệu trong notebook.

**Đầu ra:** `data_manifest.csv` với ít nhất các cột `path,label,source,group_id,split,is_augmented`; bảng thống kê; hình mẫu mỗi lớp; hàm tạo `tf.data.Dataset` riêng cho train/val/test.

**Tiêu chí hoàn thành:** không có `group_id` xuất hiện ở nhiều split; không có augmented image trong val/test; mọi file ảnh đọc được; số lượng theo manifest khớp thống kê; augmentation chỉ hoạt động ở train.

### Thành viên 2 — ML Lead: baseline, huấn luyện và thí nghiệm

**Chịu trách nhiệm:** xây model, huấn luyện hai pha, callback, class weight nếu cần, theo dõi thí nghiệm và chọn model theo validation macro-F1.

**Đầu ra:** các cell model/training trong notebook; `best_model.keras`; bảng thí nghiệm tối thiểu baseline và một cải tiến có kiểm soát.

**Tiêu chí hoàn thành:** chạy được CPU/1 GPU/2 GPU mà không assert; không tải toàn bộ ảnh vào RAM; không augmentation validation/test; callback gồm checkpoint, early stopping và giảm learning rate; kết quả tái lập gần đúng với seed 42.

### Thành viên 3 — Evaluation & API Lead: đánh giá, export và backend inference

**Chịu trách nhiệm:** metric cuối, error analysis, metadata, kiểm tra reload model, FastAPI và test hợp đồng API.

**Đầu ra:** confusion matrix, classification report, `metrics.json`, `model_metadata.json`, backend với `GET /health` và `POST /predict`, unit/integration tests.

**Tiêu chí hoàn thành:** dự đoán từ API khớp notebook trên cùng ảnh trong sai số số thực nhỏ; ảnh sai định dạng/quá lớn được từ chối rõ ràng; response có `predicted_class`, `confidence`, `probabilities`, `model_version`; CORS lấy từ biến môi trường.

### Thành viên 4 — Frontend & Integration Lead: React UI, trải nghiệm và test end-to-end

**Chịu trách nhiệm:** giao diện upload ảnh, gọi API, hiển thị kết quả, trạng thái lỗi/loading và hướng dẫn chạy toàn hệ thống.

**Đầu ra:** React app (khuyến nghị Vite + TypeScript), component upload/preview/result, cấu hình API bằng biến môi trường, README tích hợp.

**Tiêu chí hoàn thành:** kiểm tra loại/kích thước file phía client; không gửi yêu cầu khi file không hợp lệ; hiển thị xác suất bốn lớp; responsive; có thông báo không thay thế chẩn đoán chuyên môn; test thành công ít nhất một ảnh mỗi lớp và các ca lỗi phổ biến.

## 4. Lộ trình theo giai đoạn

Cuối mỗi giai đoạn phải review chéo trước khi merge.

### Giai đoạn 1 — Khóa dữ liệu và hợp đồng tích hợp

**Thời lượng gợi ý:** 1–2 ngày. **Chủ trì:** Thành viên 1. **Phối hợp:** cả nhóm.

**Công việc:** kiểm kê ảnh; suy ra `group_id`; phát hiện file hỏng/hash trùng; tạo split manifest; thống nhất label order, input shape, preprocessing và schema API; tạo skeleton notebook theo thứ tự Run All.

**Cổng nghiệm thu:** Thành viên 2 xác nhận dataset dùng được; Thành viên 3 xác nhận schema metadata/API đủ thông tin; Thành viên 4 xác nhận response phù hợp UI. Chưa đạt thì chưa bắt đầu train.

### Giai đoạn 2 — Xây notebook huấn luyện end-to-end

**Thời lượng gợi ý:** 2–4 ngày. **Chủ trì:** Thành viên 2. **Hỗ trợ:** Thành viên 1.

**Công việc:** hoàn thiện `tf.data`; baseline; transfer learning hai pha; callback; biểu đồ; lưu best model. Thành viên 1 review mọi cell liên quan split/augmentation.

**Cổng nghiệm thu:** restart kernel → Run All thành công; có checkpoint; biểu đồ train/val hợp lý; model được chọn bằng validation, chưa dùng test để chỉnh siêu tham số.

### Giai đoạn 3 — Đánh giá khóa, export và backend API

**Thời lượng gợi ý:** 2–3 ngày. **Chủ trì:** Thành viên 3. **Hỗ trợ:** Thành viên 2.

**Công việc:** chạy test đúng một lần; error analysis; tạo metadata; reload smoke test; xây FastAPI; so sánh kết quả API/notebook.

**Cổng nghiệm thu:** API khởi động từ README; test backend pass; tổng probabilities xấp xỉ 1; class order đọc từ metadata; ít nhất 10 ảnh được đối chiếu notebook/API.

### Giai đoạn 4 — React, tích hợp và đóng gói sản phẩm

**Thời lượng gợi ý:** 2–3 ngày. **Chủ trì:** Thành viên 4. **Phối hợp:** cả nhóm.

**Công việc:** hoàn thiện UI; kết nối backend; kiểm thử end-to-end; README; chạy lại toàn bộ trên máy sạch/môi trường sạch.

**Cổng nghiệm thu cuối:** cả bốn thành viên cùng chạy demo từ đầu; không dùng file/biến chỉ tồn tại trên máy của một người; một người khác nhóm có thể làm theo README để chạy được.

## 5. Thứ tự cell bắt buộc của notebook cuối

1. Giới thiệu bài toán, định nghĩa bốn lớp và giới hạn sử dụng.
2. Cài/import thư viện và in phiên bản.
3. Config tập trung: path tương đối, seed, image size, batch size, epochs.
4. Phát hiện thiết bị; cấu hình strategy/mixed precision có fallback.
5. Đọc hoặc tái tạo manifest có kiểm tra checksum/quy tắc.
6. Data audit và EDA ngắn gọn.
7. Kiểm tra leakage bằng `group_id` và duplicate hash.
8. Tạo train/val/test datasets; hiển thị một batch sau augmentation.
9. Xây model và in summary.
10. Huấn luyện pha 1 (frozen backbone).
11. Fine-tune pha 2.
12. Vẽ loss/metric và chọn checkpoint tốt nhất.
13. Đánh giá validation; quyết định model cuối.
14. Đánh giá test một lần: report, confusion matrix, error analysis.
15. Lưu model, metadata và metrics.
16. Xóa model khỏi bộ nhớ, load lại artifact và dự đoán smoke test.
17. In tóm tắt đường dẫn artifact và kết luận.

Mọi cell phải chạy theo thứ tự mà không cần bấm lại cell, không dùng biến từ lần chạy cũ và không chứa đường dẫn cá nhân/Kaggle cố định.

## 6. Checklist tích hợp và Definition of Done

### Dữ liệu

- [ ] Đếm ảnh theo lớp và nguồn khớp manifest.
- [ ] Ảnh hỏng/trùng được báo cáo, không âm thầm bỏ qua.
- [ ] Giao của tập `group_id` giữa train/val/test là rỗng.
- [ ] Validation/test không chứa `aug_*`.
- [ ] Class index giống nhau trong notebook, metadata, API và React.

### Mô hình/notebook

- [ ] Restart kernel + Run All thành công một lượt.
- [ ] Chạy được khi không có GPU; batch size có thể cấu hình.
- [ ] Checkpoint chọn theo validation macro-F1.
- [ ] Có accuracy, macro-F1, per-class F1 và confusion matrix trên test.
- [ ] Model reload cho kết quả khớp trước khi save.

### Backend/frontend

- [ ] `/health` báo model đã load và đúng version.
- [ ] `/predict` xử lý ảnh hợp lệ và từ chối file lỗi an toàn.
- [ ] Notebook và API cho cùng dự đoán/xác suất gần như nhau trên fixture.
- [ ] React có preview, loading, error, kết quả và low-confidence warning.
- [ ] Backend tests pass; frontend tests và production build pass.
- [ ] README đủ để người khác chạy demo.

### Nguyên tắc Git để bốn người không giẫm việc

- Mỗi người dùng branch riêng: `data/*`, `model/*`, `api/*`, `frontend/*`.
- Không để nhiều người sửa cùng notebook trực tiếp trong cùng thời điểm. Thành viên 2 là owner notebook; thành viên 1 và 3 bàn giao cell/code hoặc review qua PR.
- PR nhỏ theo từng giai đoạn, kèm ảnh kết quả/test log; ít nhất một người review.
- Không commit dataset, môi trường ảo, cache, model dung lượng lớn nếu kho không dùng Git LFS.
- Artifact luôn có version và checksum; frontend/backend chỉ dùng artifact đã được khóa.

## 7. Rủi ro cần theo dõi

| Rủi ro | Dấu hiệu | Cách xử lý |
|---|---|---|
| Leakage từ góc chụp/augment | validation rất cao bất thường | split theo `group_id`, duplicate hash audit |
| Domain shift khi dùng ảnh mới | confidence cao nhưng sai | test ảnh ngoài tập, cảnh báo low confidence, thu thập dữ liệu mới |
| Overfitting do tập nhỏ | train tăng, val macro-F1 giảm | augmentation hợp lý, early stopping, freeze/fine-tune có kiểm soát |
| Lệch lớp | accuracy ổn nhưng lớp nhỏ recall thấp | macro-F1, class weight, per-class report |
| Train/serve skew | API khác notebook | metadata + một hàm preprocessing chuẩn + parity test |
| Tên lớp mơ hồ | UI diễn giải sai bệnh | xác nhận với giảng viên/chuyên gia trước khi viết mô tả |
| Notebook phụ thuộc Kaggle/GPU | Run All lỗi trên máy khác | relative path, fallback CPU, requirements có version |

Ưu tiên của dự án là đánh giá đáng tin cậy và pipeline tái lập được. Chỉ tối ưu độ chính xác sau khi các kiểm tra leakage, parity và Run All đã đạt.
