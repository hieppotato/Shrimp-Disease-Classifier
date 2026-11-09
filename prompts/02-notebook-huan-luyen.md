# Giai đoạn 2 — Notebook huấn luyện end-to-end

Bạn là ML engineer. Dựa duy nhất trên manifest đã khóa ở giai đoạn 1, hoàn thiện `shrimp_disease_classifier.ipynb` để chạy Run All từ kernel sạch.

Hỗ trợ CPU, 1 GPU và nhiều GPU; mixed precision chỉ bật khi phần cứng phù hợp. Dùng `tf.data`, decode cả JPEG/PNG, augmentation chỉ cho train và preprocessing nhất quán.

Xây baseline transfer learning với backbone pretrained, classifier 4 lớp và hai pha huấn luyện: freeze backbone rồi fine-tune các layer cuối với learning rate nhỏ. Dùng checkpoint theo validation macro-F1, early stopping, ReduceLROnPlateau và class weights nếu phân tích cho thấy cần.

So sánh baseline với đúng một cải tiến, ví dụ RGB so với grayscale/CLAHE hoặc ConvNeXtTiny so với EfficientNetB0, đồng thời giữ test set nguyên vẹn. Không triển khai “FGSM” giả bằng nhiễu ngẫu nhiên.

Ghi config, seed, lịch sử, thời gian chạy và tài nguyên. Lưu model tốt nhất cùng label order. Sau mỗi phần thêm assert/sanity check; loại bỏ biến ngầm phụ thuộc vào thứ tự chạy cell.
