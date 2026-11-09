"""Generate a detailed technical defense script in DOCX format."""

from __future__ import annotations

import json
from pathlib import Path

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "deliverables"
ASSETS = OUT / "assets"
OUT.mkdir(exist_ok=True)

stats = json.loads((ROOT / "artifacts/data/stats.json").read_text(encoding="utf-8"))
metrics = json.loads((ROOT / "artifacts/model/metrics.json").read_text(encoding="utf-8"))
metadata = json.loads((ROOT / "artifacts/model/model_metadata.json").read_text(encoding="utf-8"))
training = json.loads((ROOT / "artifacts/training/training_metadata.json").read_text(encoding="utf-8"))
e2e = json.loads((ROOT / "artifacts/e2e/e2e_results.json").read_text(encoding="utf-8"))

GREEN = "167A60"
MINT = "2ED3A3"
DARK = "102723"
LIGHT = "E9F3F0"
YELLOW = "F4CE73"
RED = "C84A42"

doc = Document()
section = doc.sections[0]
section.top_margin = Cm(2.0)
section.bottom_margin = Cm(1.8)
section.left_margin = Cm(2.4)
section.right_margin = Cm(2.1)

styles = doc.styles
styles["Normal"].font.name = "Arial"
styles["Normal"].font.size = Pt(11)
styles["Normal"].paragraph_format.space_after = Pt(6)
for name, size, color in [
    ("Title", 28, GREEN),
    ("Heading 1", 18, GREEN),
    ("Heading 2", 14, "1E8D70"),
    ("Heading 3", 12, DARK),
]:
    styles[name].font.name = "Arial"
    styles[name].font.size = Pt(size)
    styles[name].font.bold = True
    styles[name].font.color.rgb = RGBColor.from_string(color)


def shade(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def table(headers, rows):
    result = doc.add_table(rows=1, cols=len(headers))
    result.style = "Table Grid"
    result.alignment = WD_TABLE_ALIGNMENT.CENTER
    for index, header in enumerate(headers):
        cell = result.rows[0].cells[index]
        cell.text = str(header)
        shade(cell, DARK)
        for run in cell.paragraphs[0].runs:
            run.font.bold = True
            run.font.color.rgb = RGBColor.from_string("FFFFFF")
    for row in rows:
        cells = result.add_row().cells
        for index, value in enumerate(row):
            cells[index].text = str(value)
            cells[index].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    doc.add_paragraph()
    return result


def bullets(items, level=0):
    for item in items:
        p = doc.add_paragraph(style="List Bullet" if level == 0 else "List Bullet 2")
        p.add_run(item)


def numbered(items):
    for item in items:
        p = doc.add_paragraph(style="List Number")
        p.add_run(item)


def callout(title, text, color="EAF6F2"):
    box = doc.add_table(rows=1, cols=1)
    box.style = "Table Grid"
    cell = box.cell(0, 0)
    shade(cell, color)
    p = cell.paragraphs[0]
    r = p.add_run(title + ": ")
    r.bold = True
    r.font.color.rgb = RGBColor.from_string(GREEN)
    p.add_run(text)
    doc.add_paragraph()


def speech(slide, duration, text):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.4)
    r = p.add_run(f"Lời thoại gợi ý — Slide {slide} · {duration}: ")
    r.bold = True
    r.font.color.rgb = RGBColor.from_string(RED)
    p.add_run(text)


def code_block(text):
    box = doc.add_table(rows=1, cols=1)
    cell = box.cell(0, 0)
    shade(cell, "F1F4F3")
    p = cell.paragraphs[0]
    run = p.add_run(text)
    run.font.name = "Consolas"
    run.font.size = Pt(9)
    doc.add_paragraph()


# Cover
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("NỘI DUNG CHI TIẾT\nBÀI THUYẾT TRÌNH BẢO VỆ DỰ ÁN")
r.bold = True
r.font.name = "Arial"
r.font.size = Pt(26)
r.font.color.rgb = RGBColor.from_string(GREEN)
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("HỆ THỐNG PHÂN LOẠI TÌNH TRẠNG BỆNH TÔM BẰNG AI")
r.bold = True
r.font.size = Pt(20)
r.font.color.rgb = RGBColor.from_string(DARK)
if (ASSETS / "class_samples.png").exists():
    doc.add_picture(str(ASSETS / "class_samples.png"), width=Inches(6.7))
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.add_run("Người thực hiện: ______________________________\n").bold = True
p.add_run("Giảng viên hướng dẫn: ______________________________\n")
p.add_run("Thời lượng đề xuất: 18–22 phút thuyết trình + 10–15 phút phản biện\n")
p.add_run("Model v1.0.0 · Hoàn thiện ngày 07/11/2026")
doc.add_page_break()

doc.add_heading("HƯỚNG DẪN SỬ DỤNG TÀI LIỆU", level=1)
doc.add_paragraph(
    "Đây là kịch bản nội dung chi tiết đi kèm bộ slide bảo vệ. Người trình bày không nên đọc nguyên văn toàn bộ; hãy dùng "
    "phần ‘Lời thoại gợi ý’ để luyện mạch kể, còn các phần ‘Giải thích kỹ thuật’ và ‘Câu hỏi phản biện’ dùng khi Hội đồng yêu cầu đào sâu."
)
table(
    ["Phần", "Thời lượng", "Trọng tâm"],
    [
        ("1. Mở đầu", "2–3 phút", "Vấn đề, mục tiêu, phạm vi"),
        ("2. Tổng quan & phương pháp", "5–6 phút", "Data leakage, tf.data, transfer learning, kiến trúc"),
        ("3. Kết quả", "7–8 phút", "So sánh, metrics, confusion, sản phẩm, E2E"),
        ("4. Đánh giá & phát triển", "3 phút", "Ưu/nhược điểm, bài học, roadmap"),
        ("5. Kết luận & Q&A", "1–2 phút", "Giá trị cốt lõi, cảm ơn, chuyển phản biện"),
    ],
)
callout(
    "Nguyên tắc trình bày",
    "Luôn phân biệt ba loại kết quả: validation dùng chọn model; test 180 ảnh dùng đánh giá chính thức; E2E 5 ảnh chỉ kiểm tra tích hợp. Không dùng E2E smoke subset để tuyên bố độ chính xác mô hình.",
)

doc.add_heading("THÔNG ĐIỆP XUYÊN SUỐT", level=1)
doc.add_paragraph(
    "Dự án không chỉ huấn luyện một mô hình phân loại ảnh. Giá trị chính là xây dựng được một chuỗi AI có kiểm soát từ dữ liệu đến sản phẩm: "
    "manifest chống rò rỉ → huấn luyện có thể tái lập → đánh giá test trung thực → model có metadata/version → API dùng cùng preprocessing → giao diện web và kiểm thử end-to-end."
)
bullets([
    "Thông điệp 1: dữ liệu và split đúng quan trọng không kém kiến trúc model.",
    "Thông điệp 2: macro-F1/per-class recall quan trọng hơn chỉ nhìn accuracy tổng.",
    "Thông điệp 3: demo chạy được không đồng nghĩa mô hình đã đủ an toàn để chẩn đoán.",
])

doc.add_page_break()
doc.add_heading("1. MỞ ĐẦU — GIỚI THIỆU DỰ ÁN", level=1)

doc.add_heading("1.1 Tên dự án", level=2)
doc.add_paragraph("Tên dự án: Hệ thống phân loại tình trạng bệnh tôm bằng trí tuệ nhân tạo — Shrimp Disease Classifier.")
speech(
    "1",
    "30–40 giây",
    "Kính thưa Hội đồng và Giảng viên hướng dẫn. Đề tài của em/nhóm em là xây dựng hệ thống phân loại tình trạng bệnh tôm bằng AI. "
    "Sản phẩm cuối không dừng ở notebook mà gồm model versioned, API và giao diện web có thể thử nghiệm trực tiếp.",
)

doc.add_heading("1.2 Lý do chọn đề tài — tính cấp thiết", level=2)
doc.add_paragraph(
    "Trong nuôi trồng thủy sản, phát hiện muộn có thể khiến tình trạng bệnh lan rộng và tăng thiệt hại. Quan sát bằng mắt có ưu điểm nhanh nhưng phụ thuộc kinh nghiệm, "
    "điều kiện ánh sáng, góc chụp và mức độ biểu hiện. Mô hình thị giác máy tính có thể hỗ trợ bước sàng lọc ban đầu bằng cách trả về cả nhãn và phân bố xác suất."
)
doc.add_paragraph(
    "Khoảng trống mà dự án giải quyết gồm hai lớp. Lớp thứ nhất là bài toán ML: dữ liệu nhỏ, không cân bằng nhẹ, có ảnh nhiều góc và ảnh augment nên rất dễ leakage. "
    "Lớp thứ hai là khoảng cách triển khai: preprocessing trong notebook thường khác backend, class order có thể hard-code sai, model thiếu metadata và UI không cảnh báo độ tin cậy thấp."
)
speech(
    "2",
    "1 phút",
    "Lý do em chọn đề tài không chỉ vì phân loại ảnh là một bài toán phổ biến. Điểm cấp thiết là nếu quy trình dữ liệu sai, mô hình có thể cho kết quả đẹp giả tạo do ảnh cùng đối tượng xuất hiện ở cả train và test. "
    "Vì vậy em tập trung cả vào tính trung thực của đánh giá và khả năng đưa model vào một luồng sử dụng thực tế.",
)
callout(
    "Cách diễn đạt an toàn",
    "Không nói hệ thống ‘chẩn đoán bệnh’. Hãy nói ‘hỗ trợ phân loại/sàng lọc tình trạng từ ảnh’ và nhấn mạnh cần chuyên gia hoặc xét nghiệm để đưa ra kết luận chuyên môn.",
)

doc.add_heading("1.3 Mục tiêu dự án theo hướng SMART", level=2)
table(
    ["Thuộc tính", "Cụ thể hóa trong dự án"],
    [
        ("Specific", "Phân loại đúng bốn lớp BG, Healthy, WSSV, WSSV_BG; cung cấp API và web UI."),
        ("Measurable", "Đo accuracy, macro precision/recall/F1, per-class, log-loss, ECE, latency và test pass rate."),
        ("Achievable", "Dùng transfer learning EfficientNetB0 thay vì huấn luyện CNN lớn từ đầu."),
        ("Relevant", "Giải quyết nhu cầu sàng lọc nhanh và minh bạch xác suất/độ tin cậy."),
        ("Time-bound", "Triển khai theo bốn giai đoạn: dữ liệu → model → API/evaluation → frontend/E2E."),
    ],
)
doc.add_paragraph("Các tiêu chí hoàn thành kỹ thuật:")
bullets([
    "Manifest khóa và các assert không leakage theo group/hash.",
    "Notebook chạy Run All từ kernel sạch, hỗ trợ CPU/1 GPU/multi-GPU.",
    "Baseline và đúng một cải tiến được so sánh bằng validation macro-F1.",
    "Test chỉ được sử dụng sau khi chọn model.",
    "Xuất best_model.keras, model_metadata.json, metrics.json và smoke test process mới.",
    "Backend, frontend tests/build và E2E API thật đều pass.",
])

doc.add_heading("1.4 Phạm vi và đối tượng", level=2)
table(
    ["Nội dung", "Phạm vi"],
    [
        ("Lớp đầu ra", "BG, Healthy, WSSV, WSSV_BG"),
        ("Dữ liệu", "3.149 ảnh kiểm kê; 2.552 ảnh trong manifest khóa"),
        ("Đầu vào vận hành", "Một file JPG/JPEG/PNG, tối đa 10 MB"),
        ("Đối tượng", "Nghiên cứu/học tập, kỹ thuật viên hoặc người nuôi cần tham khảo ban đầu"),
        ("Ngoài phạm vi", "Chẩn đoán lâm sàng, phác đồ điều trị, dự báo dịch tễ hoặc quyết định tự động"),
    ],
)
speech(
    "3",
    "1 phút",
    "Phạm vi dự án được giới hạn rõ ở bốn lớp và một ảnh mỗi lần dự đoán. Người dùng mục tiêu là người cần một kết quả tham khảo nhanh. "
    "Dự án không tuyên bố thay thế chuyên gia và cũng chưa đánh giá trên nhiều trang trại hay thiết bị ngoài miền dữ liệu hiện tại.",
)

doc.add_page_break()
doc.add_heading("2. TỔNG QUAN VÀ PHƯƠNG PHÁP THỰC HIỆN", level=1)

doc.add_heading("2.1 Cơ sở lý thuyết", level=2)
doc.add_heading("2.1.1 Phân loại ảnh đa lớp", level=3)
doc.add_paragraph(
    "Với ảnh đầu vào x, mô hình sinh vector logits z gồm bốn phần tử. Softmax chuyển logits thành xác suất p_k = exp(z_k) / Σ_j exp(z_j). "
    "Nhãn dự đoán là argmax của vector xác suất. Hàm mất mát sparse categorical cross-entropy cho một mẫu là L = −log(p_y), trong đó y là nhãn thật."
)
code_block("p_k = exp(z_k) / Σ_j exp(z_j)\nŷ = argmax_k p_k\nL_CE = −log(p_y)")

doc.add_heading("2.1.2 Transfer learning và EfficientNetB0", level=3)
doc.add_paragraph(
    "Transfer learning tận dụng đặc trưng đã học trên ImageNet. EfficientNet sử dụng compound scaling để cân bằng depth, width và resolution, phù hợp làm backbone gọn hơn so với nhiều CNN lớn. "
    "Dự án chọn EfficientNetB0 vì tài nguyên huấn luyện là CPU, dữ liệu không đủ lớn để huấn luyện từ đầu và yêu cầu đầu vào 224×224 phù hợp với pipeline."
)
doc.add_paragraph(
    "Pha freeze giữ nguyên backbone để classifier mới học ánh xạ từ đặc trưng ImageNet sang bốn lớp tôm. Sau khi classifier ổn định, dự án mở 30 layer cuối và fine-tune với learning rate nhỏ 1e-5. "
    "BatchNorm vẫn chạy ở inference mode nhằm tránh làm hỏng moving statistics khi batch size chỉ là 16."
)

doc.add_heading("2.1.3 Vì sao dùng macro-F1", level=3)
doc.add_paragraph(
    "Accuracy = số dự đoán đúng / tổng mẫu. Tuy nhiên accuracy tổng bị chi phối bởi lớp nhiều mẫu. Với mỗi lớp c, precision_c = TP_c/(TP_c+FP_c), recall_c = TP_c/(TP_c+FN_c), "
    "F1_c = 2·precision_c·recall_c/(precision_c+recall_c). Macro-F1 là trung bình F1 của bốn lớp, vì vậy lớp BG có trọng số ngang Healthy dù support khác nhau."
)
code_block("F1_c = 2·P_c·R_c / (P_c + R_c)\nMacro-F1 = (1/C)·Σ_c F1_c")

doc.add_heading("2.1.4 Calibration và ECE", level=3)
doc.add_paragraph(
    "Expected Calibration Error chia dự đoán thành các confidence bin và đo khoảng cách giữa confidence trung bình với accuracy thực tế trong từng bin. "
    "ECE thấp không chứng minh mô hình đúng, nhưng phản ánh xác suất có gần với tần suất đúng hay không. Dự án báo cáo ECE 10 bins = 7,95%."
)

doc.add_heading("2.2 Pipeline dữ liệu và chống leakage", level=2)
if (ASSETS / "architecture.png").exists():
    doc.add_picture(str(ASSETS / "architecture.png"), width=Inches(6.7))
doc.add_heading("2.2.1 Tạo semantic group", level=3)
doc.add_paragraph(
    "Tên ảnh chứa nhiều view của cùng đối tượng, ví dụ BG-1-img-1, BG-1-img-2 và BG-1-img-3. Pipeline bỏ suffix -img-n để tạo semantic subject BG/BG-1. "
    "Với ảnh augment, prefix aug_<n>_ được bỏ trước khi tạo subject. Nhờ đó ảnh gốc, các view và derivative augment được gắn vào cùng group."
)
doc.add_heading("2.2.2 Nối exact duplicate bằng Union-Find", level=3)
doc.add_paragraph(
    "Mỗi file hợp lệ được tính SHA-256. Nếu hai semantic group có cùng hash nội dung, Union-Find hợp nhất chúng thành một canonical group. "
    "Root được chọn theo thứ tự từ điển để kết quả không phụ thuộc thứ tự quét file. Đây là lớp bảo vệ bổ sung khi tên file không thể hiện quan hệ nhưng nội dung trùng chính xác."
)
doc.add_heading("2.2.3 Stratified group split", level=3)
doc.add_paragraph(
    "Split được thực hiện trên canonical group, stratify theo nhãn và seed 42. Largest-remainder allocation phân bổ xấp xỉ 70/15/15 nhưng vẫn bảo toàn tổng số group. "
    "Chỉ augmented thuộc train group mới được đưa vào manifest; 597 augmented của validation/test group bị loại có chủ đích."
)
table(
    ["Kiểm tra", "Kết quả"],
    [
        ("Một group chỉ thuộc một split", "Pass"),
        ("Một SHA-256 chỉ thuộc một split", "Pass"),
        ("Validation/test không có augmented", "Pass"),
        ("Mỗi split đủ bốn lớp", "Pass"),
        ("Ảnh hợp lệ / corrupt", "3.149 / 0"),
    ],
)
speech(
    "5–6",
    "2 phút",
    "Phần quan trọng nhất của dữ liệu là em không split ngẫu nhiên theo từng file ảnh. Nếu các góc chụp của cùng một con tôm nằm ở train và test, kết quả sẽ lạc quan giả. "
    "Em chuẩn hóa subject từ tên file, nối thêm exact duplicate bằng SHA-256 rồi mới stratified split ở cấp group. Validation và test chỉ giữ ảnh original.",
)

doc.add_heading("2.3 tf.data và preprocessing nhất quán", level=2)
numbered([
    "Đọc path và class_index trực tiếp từ manifest khóa.",
    "tf.io.decode_image(..., channels=3) hỗ trợ JPEG/PNG và tạo tensor ba kênh.",
    "Resize bilinear antialias về 224×224; cast float32; clip rõ ràng về [0,255].",
    "Shuffle chỉ cho train; map song song; batch 16; prefetch AUTOTUNE.",
    "Augmentation nằm trong model và chỉ hoạt động khi training=True.",
    "EfficientNetB0 chứa rescaling nội bộ; classifier Dense dùng float32 để ổn định softmax khi mixed precision được bật.",
])
code_block(
    "read_file → decode_image(channels=3) → resize(224,224)\n"
    "→ clip(float32, 0, 255) → batch → prefetch\n"
    "train only: flip + rotation + zoom + contrast"
)
doc.add_paragraph(
    "Backend dùng Pillow để verify định dạng, ImageOps.exif_transpose để sửa hướng, convert RGB, sau đó dùng chính tf.image.resize với bilinear antialias và clip [0,255]. "
    "Color mode grayscale được nhúng bên trong model nên API luôn nhận RGB nhưng model tự chuyển grayscale→RGB ba kênh đúng như lúc huấn luyện."
)

doc.add_heading("2.4 Thiết bị, strategy và mixed precision", level=2)
doc.add_paragraph(
    "Notebook phát hiện physical GPU trước khi tạo strategy. Nhiều GPU dùng MirroredStrategy; một GPU/CPU dùng OneDeviceStrategy. Global batch size bằng batch size mỗi replica nhân số replica. "
    "Mixed precision chỉ bật nếu mọi GPU có compute capability từ 7.0; CPU và GPU không xác định capability dùng float32. Lần chạy cuối không có GPU, 12 CPU logic, policy float32."
)

doc.add_heading("2.5 Hai pha huấn luyện và callback", level=2)
table(
    ["Thành phần", "Pha freeze", "Pha fine-tune"],
    [
        ("Backbone", "Đóng băng", "Mở 30 layer cuối, trừ BatchNorm"),
        ("Learning rate", "1e-3", "1e-5"),
        ("Epoch tối đa", "8", "8"),
        ("Checkpoint", "Max validation macro-F1", "Max validation macro-F1"),
        ("Class weights", "Có", "Có"),
    ],
)
doc.add_paragraph(
    "ModelCheckpoint lưu checkpoint tốt nhất theo val_macro_f1. EarlyStopping dừng khi metric không cải thiện trong 4 epoch và restore best weights. ReduceLROnPlateau giảm learning rate hệ số 0,3 sau 2 epoch không cải thiện. "
    "Sau hai pha, notebook so sánh best val macro-F1 của hai checkpoint và giữ pha tốt hơn."
)
doc.add_heading("2.6 Class weights", level=2)
doc.add_paragraph(
    "Số train theo index là 483, 634, 573, 515. Tỷ lệ max/min = 1,313 vượt ngưỡng cấu hình 1,25 nên class weights được bật. "
    "Công thức w_c = N/(C·n_c), giúp tổng trọng số hiệu dụng của mỗi lớp bằng nhau. Các trọng số lần lượt xấp xỉ 1,141; 0,869; 0,962; 1,070."
)
code_block("w_c = N / (C · n_c)")

doc.add_heading("2.7 Kế hoạch và phân công", level=2)
table(
    ["Giai đoạn", "Công việc kỹ thuật", "Vai trò"],
    [
        ("1. Data contract", "Inventory, decode verify, hash, group split, schema", "Data engineer"),
        ("2. Modeling", "tf.data, baseline, grayscale experiment, training", "ML engineer"),
        ("3. Evaluation/API", "Metrics, export, metadata, FastAPI, parity tests", "Evaluation & backend"),
        ("4. Product", "React UI, accessibility, tests/build, E2E", "Frontend & integration"),
        ("5. Documentation", "Report, slides, demo and defense script", "Cả nhóm/đại diện trình bày"),
    ],
)
callout("Nếu làm cá nhân", "Thay cột vai trò bằng các giai đoạn công việc do cùng một người thực hiện; không nhận là làm nhóm nếu không đúng thực tế.")

doc.add_page_break()
doc.add_heading("3. KẾT QUẢ ĐẠT ĐƯỢC — NỘI DUNG TRỌNG TÂM", level=1)

doc.add_heading("3.1 Sản phẩm và artifact cuối", level=2)
bullets([
    "shrimp_disease_classifier.ipynb: pipeline Run All từ audit manifest đến export và fresh-process smoke test.",
    "best_model.keras: model khóa phiên bản 1.0.0, dung lượng khoảng 33,4 MB.",
    "model_metadata.json: class order, input, preprocessing, threshold, metrics và SHA-256 artifact.",
    "metrics.json: test metrics, per-class report, confusion matrix, high-confidence errors.",
    "FastAPI GET /health và POST /predict multipart.",
    "React/Vite/TypeScript UI: drag/drop, preview, loading, error, xác suất, low-confidence warning.",
    "pytest/Vitest/build/E2E runner và README vận hành.",
])
speech(
    "4, 13–14",
    "1,5 phút",
    "Luồng hệ thống bắt đầu từ manifest khóa. Notebook tạo model cùng metadata và metrics. Backend chỉ đọc metadata để lấy class order và đường dẫn model tương đối. "
    "Frontend lấy API URL từ biến môi trường và hiển thị toàn bộ bốn xác suất. Điều này giảm nguy cơ training-serving skew và lỗi hard-code.",
)

doc.add_heading("3.2 So sánh baseline và cải tiến", level=2)
if (ASSETS / "experiment_comparison.png").exists():
    doc.add_picture(str(ASSETS / "experiment_comparison.png"), width=Inches(6.4))
baseline = training["experiments"][0]["best_val_macro_f1"]
improved = training["experiments"][1]["best_val_macro_f1"]
doc.add_paragraph(
    f"Baseline RGB đạt validation macro-F1 {baseline*100:.2f}%. Cải tiến grayscale đạt {improved*100:.2f}%, tăng {(improved-baseline)*100:.2f} điểm phần trăm "
    f"(tăng tương đối {(improved/baseline-1)*100:.2f}%). Cả hai checkpoint tốt nhất đều đến từ pha fine-tune."
)
doc.add_paragraph(
    "Diễn giải hợp lý là grayscale có thể giảm nhiễu do màu nền/ánh sáng và khiến model tập trung vào hình thái, nhưng đây chỉ là giả thuyết từ một dataset. "
    "Không được kết luận grayscale luôn tốt hơn RGB ở mọi miền dữ liệu nếu chưa có nhiều lần chạy hoặc external validation."
)
speech(
    "8–9",
    "1,5 phút",
    "Em chỉ thay đổi đúng một yếu tố là color mode; các yếu tố còn lại được giữ nguyên. Grayscale tốt hơn baseline 2,17 điểm macro-F1 trên validation nên được khóa. "
    "Quan trọng là test chưa được sử dụng ở bước quyết định này.",
)

doc.add_heading("3.3 Đánh giá chính thức trên test set", level=2)
if (ASSETS / "test_metrics.png").exists():
    doc.add_picture(str(ASSETS / "test_metrics.png"), width=Inches(6.4))
table(
    ["Metric", "Kết quả", "Ý nghĩa"],
    [
        ("Accuracy", "64,44%", "116/180 mẫu được phân loại đúng"),
        ("Macro precision", "61,61%", "Precision trung bình ngang trọng số lớp"),
        ("Macro recall", "60,35%", "Recall trung bình ngang trọng số lớp"),
        ("Macro F1", "60,45%", "Chỉ số cân bằng precision/recall giữa bốn lớp"),
        ("Log-loss", "0,8253", "Phạt mạnh dự đoán sai nhưng tự tin"),
        ("ECE", "7,95%", "Sai lệch calibration trung bình theo 10 bins"),
    ],
)
speech(
    "10",
    "1 phút",
    "Trên 180 ảnh test khóa, accuracy là 64,44% và macro-F1 là 60,45%. Em báo cáo cả hai vì accuracy cho cái nhìn tổng thể, còn macro-F1 phản ánh công bằng hơn giữa bốn lớp. "
    "ECE khoảng 7,95% cho thấy xác suất tương đối có ý nghĩa nhưng vẫn cần calibration thêm.",
)

doc.add_heading("3.4 Phân tích theo lớp", level=2)
rows = []
for label in metadata["classes"]["names"]:
    item = metrics["per_class_report"][label]
    rows.append((label, f"{item['precision']*100:.2f}%", f"{item['recall']*100:.2f}%", f"{item['f1']*100:.2f}%", item["support"]))
table(["Lớp", "Precision", "Recall", "F1", "Support"], rows)
doc.add_paragraph(
    "Healthy có kết quả tốt nhất vì recall 84,13% và F1 77,94%. BG là lớp yếu nhất: recall 39,39%, nghĩa là chỉ 13/33 ảnh BG được nhận đúng. "
    "WSSV đạt F1 63,92%; WSSV_BG đạt 53,52%. Kết quả này chỉ ra ưu tiên cải thiện phải theo lớp, không chỉ tối ưu accuracy chung."
)

doc.add_heading("3.5 Confusion matrix và high-confidence errors", level=2)
if (ASSETS / "confusion_matrix.png").exists():
    doc.add_picture(str(ASSETS / "confusion_matrix.png"), width=Inches(5.8))
doc.add_paragraph(
    "Confusion matrix cho thấy WSSV → WSSV_BG là lỗi lớn nhất với 13/50 mẫu; BG → Healthy là 9/33 mẫu. Trong danh sách lỗi confidence cao, "
    "có mẫu WSSV bị dự đoán WSSV_BG với confidence 95,45% và BG bị dự đoán WSSV_BG với confidence 94,41%."
)
callout(
    "Hàm ý kỹ thuật",
    "low_confidence threshold không bắt được các lỗi sai nhưng tự tin cao. Cần cải thiện dữ liệu/nhãn, calibration và có thể thêm OOD/error detection; không chỉ tăng threshold tùy ý theo test.",
    "FFF4D6",
)
speech(
    "11–12",
    "1,5 phút",
    "Khi nhìn theo lớp, BG là điểm yếu rõ nhất. Confusion matrix cũng cho thấy WSSV thường bị nhầm sang WSSV_BG. Một số lỗi có confidence rất cao, nên em không xem threshold 0,60 là cơ chế an toàn tuyệt đối. "
    "Đây là lý do UI luôn giữ tuyên bố kết quả tham khảo.",
)

doc.add_heading("3.6 Backend: chuyên môn triển khai", level=2)
numbered([
    "UploadFile được đọc theo chunk và dừng ngay khi vượt giới hạn byte để không giữ file quá lớn trong bộ nhớ.",
    "Kiểm tra MIME, extension và định dạng nội dung thực tế; từ chối mismatch hoặc ảnh corrupt.",
    "Pillow verify ảnh, EXIF transpose, convert RGB; TensorFlow resize cùng cấu hình notebook.",
    "Model bundle load metadata, kiểm tra class names/index nhất quán và chặn artifact path tuyệt đối/path traversal.",
    "Xác suất ánh xạ theo metadata classes.names; predicted_index = argmax; low_confidence = confidence < 0,60.",
])
code_block(
    "POST /predict (multipart file)\n"
    "→ validate size/type/content\n"
    "→ EXIF transpose → RGB → resize/clip\n"
    "→ model(batch, training=False)\n"
    "→ predicted_class + confidence + 4 probabilities + low_confidence + version"
)

doc.add_heading("3.7 Metadata và reproducibility", level=2)
doc.add_paragraph(
    "Model metadata lưu version 1.0.0, TensorFlow 2.21.0, kích thước 224×224×3, color mode grayscale3, normalization, EXIF policy, class order, threshold 0,60, "
    "manifest SHA-256 và model SHA-256. Khi model hoặc class order thay đổi, version/metadata phải thay cùng artifact."
)
doc.add_paragraph(f"SHA-256 model cuối: {metadata['artifact']['sha256']}")

doc.add_heading("3.8 Frontend và trải nghiệm người dùng", level=2)
bullets([
    "Validate JPG/JPEG/PNG và VITE_MAX_UPLOAD_MB trước khi gọi API.",
    "URL lấy từ VITE_API_URL, không hard-code localhost trong component.",
    "State rõ ràng: initial → selected/preview → loading → success hoặc error.",
    "AbortController hỗ trợ hủy request; object URL được revoke để tránh rò rỉ bộ nhớ.",
    "Probability response phải đủ đúng bốn trường trước khi UI chấp nhận.",
    "Accessibility: input label, aria-live, role=alert, progressbar, meter, focus-visible và reduced-motion.",
])

doc.add_heading("3.9 Kiểm thử", level=2)
table(
    ["Tầng", "Kết quả", "Nội dung"],
    [
        ("Notebook", "Run All thành công", "Config → train → test → export → process mới"),
        ("Backend", "9/9 pass", "Health, parity, file corrupt, oversize, manifest, model thật"),
        ("Frontend", "5/5 pass", "Initial, invalid, loading, success, server error"),
        ("Production build", "Pass", "28 modules; JS 149,72 kB, gzip 48,71 kB"),
        ("E2E", "5/5 request không lỗi", "4 ảnh original theo class index + 1 ảnh OOD tổng hợp"),
    ],
)

doc.add_heading("3.10 End-to-end latency và cách diễn giải", level=2)
latencies = [sample["latency_ms"] for sample in e2e["samples"]]
doc.add_paragraph(
    f"GET /health đầu tiên mất {e2e['health']['latency_ms']/1000:.2f} giây vì lazy-load TensorFlow/model trên CPU. Sau khi model đã nạp, năm request có latency "
    f"{min(latencies):.0f}–{max(latencies):.0f} ms, trung bình {sum(latencies)/len(latencies):.0f} ms."
)
table(
    ["Fixture", "Nhãn thật", "Dự đoán", "Confidence", "Low confidence", "Latency"],
    [
        (
            Path(sample["source"]).name if not sample["source"].startswith("generated:") else "checkerboard OOD",
            sample["expected_class"] or "Không có",
            sample["response"]["predicted_class"],
            f"{sample['response']['confidence']*100:.2f}%",
            "Có" if sample["response"]["low_confidence"] else "Không",
            f"{sample['latency_ms']:.0f} ms",
        )
        for sample in e2e["samples"]
    ],
)
doc.add_paragraph(
    "Hai trong bốn ảnh có nhãn được dự đoán đúng. Không được suy ra accuracy 50% vì bốn ảnh này không phải mẫu ngẫu nhiên đủ lớn; test set 180 ảnh mới là nguồn chính thức cho accuracy 64,44%. "
    "Checkerboard được gắn low_confidence=true là dấu hiệu tích cực cho demo, nhưng một mẫu không đủ chứng minh OOD detection."
)
speech(
    "15",
    "1 phút",
    f"Kiểm thử cuối cho thấy notebook Run All, backend 9/9, frontend 5/5 và production build đều pass. E2E gửi thật năm request không lỗi. Cold start là {e2e['health']['latency_ms']/1000:.1f} giây, "
    f"còn inference sau warm-up trung bình khoảng {sum(latencies)/len(latencies):.0f} mili giây trên CPU.",
)

doc.add_heading("3.11 Điểm cải tiến so với giải pháp ban đầu", level=2)
table(
    ["Khía cạnh", "Ban đầu/rủi ro", "Giải pháp cuối"],
    [
        ("Split", "Cấp ảnh, dễ leakage", "Cấp group + exact duplicate hash"),
        ("Định dạng", "Chỉ quét một loại", "Audit/decode JPG/JPEG/PNG"),
        ("Thiết bị", "Phụ thuộc multi-GPU", "CPU/1 GPU/multi-GPU tự động"),
        ("Mixed precision", "Bật cứng", "Chỉ bật khi GPU phù hợp"),
        ("Model selection", "Accuracy/epoch cuối", "Checkpoint validation macro-F1"),
        ("Test", "Có nguy cơ dùng tuning", "Chỉ mở sau khi chọn model"),
        ("Deployment", "Không contract", "Model + metadata + FastAPI + React + tests"),
    ],
)

doc.add_page_break()
doc.add_heading("4. ĐÁNH GIÁ VÀ HƯỚNG PHÁT TRIỂN", level=1)

doc.add_heading("4.1 Ưu điểm", level=2)
bullets([
    "Tính toàn vẹn dữ liệu: group/hash split, manifest SHA-256 và validation/test original-only.",
    "Tính tái lập: seed/config/history/runtime/device được lưu; artifact có checksum và version.",
    "Tính trung thực: test không dùng chọn model; báo cáo cả per-class và lỗi tự tin cao.",
    "Tính triển khai: preprocessing dùng chung, metadata-driven class order, upload validation.",
    "Tính sản phẩm: UI responsive, cảnh báo confidence và test tự động nhiều tầng.",
])

doc.add_heading("4.2 Hạn chế", level=2)
bullets([
    "Macro-F1 60,45% và accuracy 64,44% chưa đủ cho chẩn đoán độc lập.",
    "Recall BG 39,39%; WSSV và WSSV_BG nhầm lẫn đáng kể.",
    "Dataset có thể thiếu đa dạng trang trại, thiết bị, ánh sáng, giai đoạn bệnh và giống tôm.",
    "Không có external test set từ nguồn hoàn toàn độc lập; grayscale mới được so sánh trong một lần split/run.",
    "Threshold 0,60 cố định, chưa calibration trên tập riêng; high-confidence errors vẫn tồn tại.",
    "Cold start CPU 12,7 giây; chưa load test đồng thời, monitoring hoặc bảo mật production đầy đủ.",
    "Checkerboard chỉ là OOD smoke fixture, không đại diện cho phân phối ảnh ngoài miền thực tế.",
])
speech(
    "17",
    "1 phút",
    "Điểm mạnh là quy trình end-to-end minh bạch và có test. Tuy nhiên em đánh giá khách quan rằng model hiện chưa đủ tốt để chẩn đoán. Điểm yếu lớn nhất là BG và nhầm WSSV với WSSV_BG. "
    "Ngoài ra chưa có external validation từ trang trại hoặc thiết bị khác.",
)

doc.add_heading("4.3 Bài học kinh nghiệm", level=2)
numbered([
    "Không được coi nhiều ảnh là nhiều mẫu độc lập nếu chúng thuộc cùng một subject.",
    "Một metric tổng không đủ; cần per-class, confusion matrix, calibration và error analysis.",
    "Không tối ưu threshold hoặc kiến trúc dựa trên test; nếu làm vậy test không còn là đánh giá khách quan.",
    "Preprocessing là một phần của model contract, không phải chi tiết phụ của frontend/backend.",
    "Artifact phải đi cùng class order, version, checksum và schema để tránh lỗi tích hợp im lặng.",
    "Automated tests bắt được lỗi contract và state UI mà demo thủ công dễ bỏ sót.",
])

doc.add_heading("4.4 Hướng phát triển kỹ thuật", level=2)
table(
    ["Ưu tiên", "Hướng", "Thiết kế đánh giá"],
    [
        ("P0", "Thu thập ảnh nhiều trại/thiết bị và chuyên gia rà nhãn", "External group test không trùng nguồn"),
        ("P0", "Phân tích BG, WSSV↔WSSV_BG và hard-example sampling", "So sánh per-class recall/F1 trên validation"),
        ("P1", "Temperature scaling", "Fit trên calibration split, không dùng test"),
        ("P1", "OOD detector/abstention", "AUROC/AUPR trên OOD set thực, coverage-risk curve"),
        ("P1", "EfficientNetV2/ConvNeXt/ensemble hoặc multi-view", "Repeated group split hoặc cross-validation"),
        ("P2", "TFLite/ONNX/quantization, warm-up worker", "Latency p50/p95 và model size"),
        ("P2", "Model registry, drift monitoring, expert feedback", "Theo dõi data/label drift và rollback"),
    ],
)
doc.add_heading("4.5 Hướng thương mại hóa có kiểm soát", level=2)
doc.add_paragraph(
    "Nếu phát triển thành sản phẩm, hệ thống nên được định vị là decision-support tool. Luồng sử dụng nên có human-in-the-loop: AI sàng lọc → người dùng cung cấp thêm thông tin → chuyên gia xác nhận. "
    "Cần thỏa thuận dữ liệu, bảo vệ quyền riêng tư, logging có kiểm soát, SLA, cảnh báo model version và quy trình xử lý khi model không sẵn sàng."
)
speech(
    "18–19",
    "1,5 phút",
    "Bài học lớn nhất là phải thiết kế dữ liệu, model và sản phẩm như một hệ thống thống nhất. Hướng ưu tiên không phải thay backbone ngay, mà là có thêm dữ liệu thực địa được chuyên gia xác minh, tập trung vào lớp BG và cặp WSSV/WSSV_BG. "
    "Sau đó mới calibration, OOD và tối ưu serving.",
)

doc.add_page_break()
doc.add_heading("5. KẾT LUẬN VÀ Q&A", level=1)

doc.add_heading("5.1 Tóm tắt ngắn", level=2)
doc.add_paragraph(
    "Dự án đã hoàn thành một hệ thống AI phân loại ảnh tôm có thể tái lập và trình diễn: dữ liệu chống leakage, model transfer learning có đánh giá test trung thực, artifact versioned, FastAPI và React UI. "
    "Giá trị hiện tại phù hợp học tập, nghiên cứu và sàng lọc tham khảo; chưa thay thế chuyên gia do hiệu năng theo lớp còn hạn chế."
)
speech(
    "20",
    "45 giây",
    "Tóm lại, dự án đã hoàn thành chuỗi dữ liệu, model, API, web và E2E. Giá trị cốt lõi là quy trình kỹ thuật minh bạch và có thể bàn giao, không chỉ là một con số accuracy. "
    "Em khẳng định đây là công cụ tham khảo và định hướng tiếp theo là dữ liệu thực địa cùng external validation.",
)

doc.add_heading("5.2 Lời cảm ơn", level=2)
doc.add_paragraph(
    "Em/nhóm em xin trân trọng cảm ơn Hội đồng đánh giá, Giảng viên hướng dẫn và các thầy cô đã dành thời gian lắng nghe, góp ý và phản biện. "
    "Những góp ý của Hội đồng là cơ sở quan trọng để dự án tiếp tục được hoàn thiện cả về chất lượng mô hình và khả năng triển khai thực tế."
)
speech("21", "20 giây", "Phần trình bày của em/nhóm em xin kết thúc tại đây. Em/nhóm em xin trân trọng cảm ơn và sẵn sàng trả lời câu hỏi của Hội đồng.")

doc.add_heading("5.3 Bộ câu hỏi phản biện chuyên môn và ý trả lời", level=2)
qa = [
    (
        "1. Vì sao không chia train/test ngẫu nhiên theo ảnh?",
        "Vì các ảnh -img-1/2/3 và ảnh augment có thể thuộc cùng một đối tượng. Split theo ảnh gây leakage và làm test lạc quan giả. Dự án tạo canonical group từ semantic subject và exact hash rồi split ở cấp group.",
    ),
    (
        "2. Vì sao test chỉ có 180 ảnh nhưng train có 2.205 ảnh?",
        "Split được thực hiện theo group original 70/15/15. Train sau đó nhận thêm augmented của train group, còn validation/test chỉ giữ original. Vì vậy số ảnh train tăng nhưng group ratio vẫn khoảng 70/15/15.",
    ),
    (
        "3. Tại sao dùng macro-F1 để checkpoint?",
        "Macro-F1 cho mỗi lớp trọng số ngang nhau. Nếu dùng accuracy, lớp Healthy nhiều mẫu và dễ hơn có thể che khuất recall rất thấp của BG.",
    ),
    (
        "4. Tại sao EfficientNetB0?",
        "Đây là backbone pretrained tương đối gọn, phù hợp CPU và ảnh 224×224. Dữ liệu không đủ lớn để huấn luyện CNN sâu từ đầu. Tuy nhiên lựa chọn chưa chứng minh tối ưu tuyệt đối; future work cần benchmark thêm.",
    ),
    (
        "5. Vì sao phải freeze rồi mới fine-tune?",
        "Classifier mới khởi tạo ngẫu nhiên. Nếu mở backbone ngay, gradient lớn có thể phá đặc trưng pretrained. Pha freeze học head trước; fine-tune sau với LR nhỏ để thích nghi từ từ.",
    ),
    (
        "6. Tại sao BatchNorm được giữ inference mode?",
        "Batch size 16 khá nhỏ; cập nhật moving mean/variance có thể gây bất ổn và làm mất thống kê pretrained. Các weight convolution cuối vẫn nhận gradient dù backbone được gọi training=False.",
    ),
    (
        "7. Grayscale tốt hơn RGB có ý nghĩa gì?",
        "Trên validation split này, grayscale tăng 2,17 điểm macro-F1. Có thể nó giảm nhiễu màu/ánh sáng, nhưng cần repeated runs và external validation trước khi khái quát hóa.",
    ),
    (
        "8. Tại sao không thử nhiều cải tiến rồi lấy cái tốt nhất?",
        "Yêu cầu thí nghiệm là đúng một cải tiến để kiểm soát biến và tránh multiple-comparison/search quá mức trên validation. Test chỉ đánh giá model đã khóa.",
    ),
    (
        "9. Class weights có cần thiết khi chênh lệch không lớn?",
        "Tỷ lệ max/min là 1,313, vượt ngưỡng định trước 1,25. Class weights theo N/(C·n_c) được dùng nhất quán ở cả hai thí nghiệm. Đây là quyết định từ train, không nhìn validation/test.",
    ),
    (
        "10. Accuracy 64,44% có đủ tốt không?",
        "Không đủ cho chẩn đoán độc lập. Nó chứng minh pipeline hoạt động và có tín hiệu học, nhưng recall BG 39,39% cùng high-confidence errors đòi hỏi thêm dữ liệu và external validation.",
    ),
    (
        "11. Threshold 0,60 được chọn thế nào?",
        "Đây là ngưỡng vận hành cố định trước test để gắn cờ cảnh báo, không thay đổi argmax. Nó chưa được tối ưu calibration; phiên bản sau nên chọn trên calibration split riêng.",
    ),
    (
        "12. Tại sao có lỗi sai confidence trên 90%?",
        "Softmax confidence không đồng nghĩa xác suất đúng, nhất là khi domain shift hoặc nhãn/đặc trưng chồng lấn. Log-loss và ECE giúp nhìn vấn đề; cần calibration và OOD evaluation độc lập.",
    ),
    (
        "13. ECE 7,95% nói lên điều gì?",
        "Theo 10 bins, confidence trung bình lệch accuracy khoảng 7,95 điểm phần trăm có trọng số. ECE phụ thuộc binning và không phản ánh phân biệt lớp, nên phải đọc cùng accuracy/F1/log-loss.",
    ),
    (
        "14. Vì sao API dùng Pillow và TensorFlow cùng lúc?",
        "Pillow phù hợp verify content, EXIF transpose và RGB conversion. TensorFlow resize cùng cấu hình notebook để giảm training-serving skew. Model vẫn chứa normalization/color transform nội bộ.",
    ),
    (
        "15. Làm sao đảm bảo class order không bị sai?",
        "Class order được suy ra từ class_index manifest và lưu vào metadata. Backend validate names/index_by_name rồi ánh xạ xác suất theo danh sách đó; không hard-code BG/Healthy trong inference code.",
    ),
    (
        "16. Vì sao E2E chỉ đúng 2/4 ảnh?",
        "Đó là bốn fixture cố định để kiểm tra luồng, không phải sample thống kê. Kết quả phù hợp với lỗi đã thấy trong confusion matrix. Accuracy chính thức phải lấy từ 180 ảnh test là 64,44%.",
    ),
    (
        "17. Checkerboard low-confidence có chứng minh OOD detection?",
        "Không. Một fixture chỉ chứng minh cờ hoạt động ở trường hợp đó. Cần tập OOD thực gồm loài khác, nền khác, ảnh hỏng/không liên quan và đánh giá AUROC/AUPR hoặc risk-coverage.",
    ),
    (
        "18. Tại sao cold start 12,7 giây?",
        "Backend lazy-load TensorFlow và model 33,4 MB ở request health đầu tiên trên CPU. Có thể giảm bằng preload ở startup, warm-up inference, worker luôn nóng, TFLite/ONNX hoặc GPU serving.",
    ),
    (
        "19. Nếu dữ liệu mới có class khác thì sao?",
        "Model hiện là closed-set bốn lớp và có thể ép ảnh lạ vào một lớp. Cần OOD/unknown policy hoặc retrain với class mới; metadata/schema/model version phải cập nhật đồng bộ.",
    ),
    (
        "20. Bước tiếp theo quan trọng nhất?",
        "Thu thập external data theo trang trại/thiết bị và chuyên gia rà nhãn, sau đó đánh giá group/external test. Đây có khả năng tạo giá trị lớn hơn việc chỉ thay backbone.",
    ),
]
for question, answer in qa:
    p = doc.add_paragraph()
    r = p.add_run(question)
    r.bold = True
    r.font.color.rgb = RGBColor.from_string(GREEN)
    doc.add_paragraph(answer)

doc.add_heading("5.4 Kịch bản demo trực tiếp", level=2)
numbered([
    "Mở /health trước để chứng minh model version 1.0.0 và class order đủ bốn lớp.",
    "Mở frontend, chỉ vào tuyên bố ‘kết quả tham khảo’. Chọn một ảnh hợp lệ và cho thấy preview.",
    "Bấm phân tích, giải thích trạng thái loading và khả năng hủy.",
    "Khi có kết quả, đọc predicted_class, confidence và bốn probability bars; nếu low_confidence thì nhấn mạnh cảnh báo.",
    "Thử một file sai định dạng hoặc quá lớn nếu còn thời gian để chứng minh validation trước API.",
])
callout(
    "Phương án dự phòng demo",
    "Chuẩn bị sẵn ảnh chụp màn hình/video ngắn và e2e_results.json. Nếu mạng/process lỗi, trình bày artifact, test pass và response JSON thay vì dành quá nhiều thời gian sửa lỗi trước Hội đồng.",
    "FFF4D6",
)

doc.add_heading("5.5 Checklist trước khi bảo vệ", level=2)
bullets([
    "Điền tên người thực hiện, lớp, giảng viên hướng dẫn trong Word và PowerPoint.",
    "Chạy backend trước; gọi /health và warm-up một ảnh để tránh cold start trong demo.",
    "Kiểm tra VITE_API_URL và SHRIMP_CORS_ORIGINS đúng origin frontend.",
    "Chuẩn bị 2–3 ảnh demo: một dự đoán đúng confidence cao, một low-confidence, một file lỗi.",
    "Không tuyên bố 2/4 E2E là accuracy; dùng test 180 ảnh.",
    "Luyện trả lời về leakage, macro-F1, grayscale, BG recall, threshold và external validation.",
    "Giữ câu trả lời phản biện theo cấu trúc: thừa nhận giới hạn → bằng chứng số liệu → hướng xử lý.",
])

doc.add_heading("TÀI LIỆU THAM KHẢO KỸ THUẬT", level=1)
for item in [
    "Tan, M. & Le, Q. V. (2019). EfficientNet: Rethinking Model Scaling for Convolutional Neural Networks. PMLR 97:6105–6114. https://proceedings.mlr.press/v97/tan19a.html",
    "TensorFlow. Transfer learning & fine-tuning. https://www.tensorflow.org/guide/keras/transfer_learning",
    "FastAPI. Request Files / UploadFile. https://fastapi.tiangolo.com/tutorial/request-files/",
    "Vite. Environment Variables and Modes. https://vite.dev/guide/env-and-mode",
    "Artifact dự án: stats.json, training_metadata.json, model_metadata.json, metrics.json, e2e_results.json.",
]:
    doc.add_paragraph(item)

for section in doc.sections:
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    footer.add_run("Kịch bản bảo vệ kỹ thuật · Shrimp Disease Classifier · Model v1.0.0")

output = OUT / "Noi_dung_chi_tiet_thuyet_trinh_bao_ve_ky_thuat.docx"
doc.save(output)
print(json.dumps({
    "output": str(output),
    "bytes": output.stat().st_size,
    "paragraphs": len(doc.paragraphs),
    "tables": len(doc.tables),
    "qa_count": len(qa),
}, ensure_ascii=False, indent=2))
