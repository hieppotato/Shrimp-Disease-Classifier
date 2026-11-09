# Bàn giao pipeline dữ liệu phân loại ảnh tôm

## Kết quả kiểm kê

Pipeline `shrimp_pipeline.py` quét đệ quy JPG/JPEG/PNG, decode toàn bộ ảnh bằng
Pillow, ghi kích thước/mode/format/dung lượng, tính SHA-256 và sinh manifest có
thể tái lập với seed 42. Kết quả chi tiết nằm trong `artifacts/data/stats.json`.

- 3.149 ảnh được kiểm kê: 1.149 ảnh gốc và 2.000 ảnh augmented.
- Không có ảnh hỏng hoặc không đọc được.
- Ảnh gốc: 2.048 x 2.048 x 3; ảnh augmented: 256 x 256 x 3.
- 31 hash có nội dung trùng chính xác, bao phủ 62 file. Hash trùng được nối vào
  cùng canonical `group_id` trước khi split.
- Split ở cấp group: 292 train, 62 validation, 62 test (xấp xỉ 70/15/15).
- Manifest sử dụng 2.552 ảnh: train 2.205 (802 gốc + 1.403 augmented), validation
  167 ảnh gốc, test 180 ảnh gốc.
- 597 ảnh augmented thuộc group validation/test bị loại có chủ đích và được ghi
  trong `excluded.csv`.

## Quyết định kỹ thuật

Tên `aug_<n>_` được bỏ trước, sau đó suffix `-img-<n>` được bỏ để tạo semantic
group. Ví dụ `BG-1-img-1`, `BG-1-img-2`, `BG-1-img-3` và mọi
`aug_*_BG-1-img-*` đều thuộc `BG/BG-1`. Sau đó, các semantic group có cùng
SHA-256 được nối bằng union-find. Cách này bảo vệ đồng thời quan hệ tên file và
exact duplicate.

Split được stratify theo nhãn ở cấp group với largest-remainder allocation và
seed 42. Group được tạo từ ảnh gốc hợp lệ; augmented không có ảnh gốc tương ứng
không được phép tự tạo group. Chỉ augmented của group train mới vào manifest.

Notebook mới `shrimp_classification_pipeline.ipynb` thay cho việc sửa notebook
thử nghiệm cũ. Notebook cũ có ba rủi ro chính: bắt buộc nhiều GPU, chỉ quét PNG
trong khi dữ liệu hiện tại là JPG, và dùng split ở cấp ảnh.

## Artifacts

- `inventory.csv`: kiểm kê đầy đủ.
- `manifest.csv`: manifest hợp nhất.
- `manifest_train.csv`, `manifest_validation.csv`, `manifest_test.csv`.
- `excluded.csv`: ảnh bị loại và lý do.
- `stats.json`: thống kê audit và split.
- `leakage_checks.json`: bằng chứng các assert đã qua.
- `class_mapping.json`: thứ tự lớp ổn định.
- `contracts/`: schema metadata và hợp đồng `POST /predict`.

Chạy lại từ thư mục dự án:

```powershell
python shrimp_pipeline.py
python -m unittest discover -s tests -v
```

Môi trường tối thiểu chỉ cần Python 3.9+ và Pillow. TensorFlow chỉ cần ở giai đoạn
dataset/model/training trong notebook; GPU là tùy chọn.

## Danh sách kiểm thử trước khi train/deploy

- [x] Decode/verify toàn bộ JPG/JPEG/PNG và báo ảnh lỗi.
- [x] Mọi đường dẫn manifest là tương đối.
- [x] Mỗi `group_id` chỉ xuất hiện trong một split.
- [x] Mỗi SHA-256 chỉ xuất hiện trong một split.
- [x] `-img-1/2/3` của cùng subject không tách split.
- [x] `aug_*` không tách khỏi group ảnh gốc.
- [x] Validation/test không chứa augmented.
- [x] Train có augmented và mọi split có đủ bốn lớp.
- [x] Seed và class mapping cố định.
- [ ] Trước training: kiểm tra bằng mắt mẫu ngẫu nhiên và các exact duplicate.
- [ ] Sau training: macro-F1, confusion matrix, per-class recall, log-loss và ECE.
- [ ] Export: SHA-256 model/manifest, reload model và so khớp output trước/sau export.
- [ ] API: MIME/size/base64 lỗi, EXIF rotation, ảnh grayscale/RGBA, timeout và batch load.
