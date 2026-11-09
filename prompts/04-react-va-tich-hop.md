# Giai đoạn 4 — React và tích hợp hệ thống

Bạn là frontend và integration engineer. Tạo React + Vite + TypeScript app để thử model phân loại tôm qua FastAPI.

UI có vùng kéo/thả và chọn file, preview, nút phân tích, loading, hủy/chọn lại ảnh, thông báo lỗi, lớp dự đoán, confidence, biểu đồ xác suất đủ bốn lớp và cảnh báo khi `low_confidence=true`.

Chấp nhận JPG/JPEG/PNG và kiểm tra dung lượng trước khi gọi API. URL API lấy từ `VITE_API_URL`, không hard-code localhost trong component. Giao diện responsive, accessible cơ bản và hiển thị tuyên bố “kết quả tham khảo, không thay thế chẩn đoán chuyên môn”.

Viết test cho trạng thái ban đầu, file không hợp lệ, loading, success và server error. Cập nhật README với lệnh cài/chạy backend/frontend, biến môi trường và quy trình demo.

Thực hiện end-to-end test với ít nhất một ảnh gốc mỗi lớp và một ảnh ngoài dữ liệu; ghi nhận kết quả, độ trễ và lỗi. Cuối cùng xác nhận notebook Run All từ kernel sạch, backend tests và frontend tests/build đều pass.
