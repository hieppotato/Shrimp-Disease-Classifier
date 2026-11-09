# Giai đoạn 3 — Đánh giá, export và backend API

Bạn là ML evaluation và backend engineer. Dùng model được khóa ở giai đoạn 2 và test split trong manifest; không tuning thêm theo test.

Thêm vào cuối notebook các metric accuracy, macro precision/recall/F1, per-class report, confusion matrix chuẩn hóa và bảng các dự đoán sai có confidence cao.

Lưu `best_model.keras`, `model_metadata.json` và `metrics.json`. Metadata phải chứa model version, class names theo đúng index, image size, color mode, preprocessing, threshold và ngày tạo. Nạp lại model trong process mới và smoke-test một ảnh.

Xây FastAPI với `GET /health` và `POST /predict` multipart. Validate JPG/JPEG/PNG, giới hạn dung lượng, sửa EXIF orientation, chuyển RGB và dùng cùng preprocessing. Trả về `predicted_class`, `confidence`, `probabilities` của đủ bốn lớp, `low_confidence` và `model_version`.

Viết test chứng minh dự đoán API và notebook trên cùng fixture khớp nhau, cùng test file lỗi, file quá lớn và API health. Không hard-code đường dẫn tuyệt đối hoặc class order trong backend.
