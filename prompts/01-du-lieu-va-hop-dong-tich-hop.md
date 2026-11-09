# Giai đoạn 1 — Dữ liệu và hợp đồng tích hợp

Bạn là Data/ML engineer của dự án phân loại ảnh tôm. Hãy đọc `ydcc-shrimp-diseases-classification.ipynb`, `ShrimpImages/ShrimpImages` và `Augmented_shrimp`.

Tạo pipeline kiểm kê JPG/JPEG/PNG, kiểm tra ảnh lỗi, kích thước, phân bố lớp và hash trùng. Phân tích tên file để tạo `group_id` sao cho các góc chụp `-img-1/2/3` và mọi bản `aug_*` của cùng ảnh gốc không bao giờ nằm ở split khác nhau.

Tạo manifest train/validation/test 70/15/15 có stratification ở cấp group. Chỉ train được dùng augmented images; validation và test chỉ dùng ảnh gốc. Thêm assert tự động chứng minh không có leakage.

Đề xuất schema `model_metadata.json` và JSON của `POST /predict`. Tạo khung notebook theo thứ tự: setup → config → audit/EDA → manifest → datasets → model → training → evaluation → export → reload/smoke test.

Code phải dùng đường dẫn tương đối, seed 42, chạy được trên Windows/Kaggle và không bắt buộc GPU. Không huấn luyện model ở giai đoạn này. Bàn giao manifest, thống kê, quyết định kỹ thuật và danh sách kiểm thử.
