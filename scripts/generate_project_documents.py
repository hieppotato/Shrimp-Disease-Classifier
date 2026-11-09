"""Generate the editable project report (.docx) and defense deck (.pptx)."""

from __future__ import annotations

import json
import math
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches as DInches, Pt, RGBColor as DRGB
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.enum.dml import MSO_THEME_COLOR
from pptx.util import Inches, Pt as PPt


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "deliverables"
ASSETS = OUT / "assets"
OUT.mkdir(exist_ok=True)
ASSETS.mkdir(exist_ok=True)

stats = json.loads((ROOT / "artifacts/data/stats.json").read_text(encoding="utf-8"))
metrics = json.loads((ROOT / "artifacts/model/metrics.json").read_text(encoding="utf-8"))
metadata = json.loads((ROOT / "artifacts/model/model_metadata.json").read_text(encoding="utf-8"))
training = json.loads((ROOT / "artifacts/training/training_metadata.json").read_text(encoding="utf-8"))
e2e = json.loads((ROOT / "artifacts/e2e/e2e_results.json").read_text(encoding="utf-8"))

LABELS = metadata["classes"]["names"]
GREEN = "2ED3A3"
DARK = "071412"
PANEL = "102723"
MUTED = "9DB1AC"
WHITE = "F4FAF8"
YELLOW = "F4CE73"
RED = "FF8F84"
BLUE = "5DB7DE"


def font(size: int, bold: bool = False):
    candidates = [
        Path("C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf"),
        Path("C:/Windows/Fonts/calibrib.ttf" if bold else "C:/Windows/Fonts/calibri.ttf"),
    ]
    for candidate in candidates:
        if candidate.exists():
            return ImageFont.truetype(str(candidate), size)
    return ImageFont.load_default()


def save_bar_chart(path: Path, title: str, labels, values, *, max_value=None, suffix="", colors=None):
    width, height = 1400, 760
    img = Image.new("RGB", (width, height), "#F7FAF9")
    d = ImageDraw.Draw(img)
    d.text((70, 45), title, fill="#102723", font=font(44, True))
    max_value = max_value or max(values) * 1.15
    left, top, right, bottom = 260, 150, 1320, 660
    row_h = (bottom - top) / len(labels)
    palette = colors or ["#2ED3A3", "#5DB7DE", "#F4CE73", "#8A75D1"]
    for i, (label, value) in enumerate(zip(labels, values)):
        y = top + i * row_h + row_h * 0.18
        h = row_h * 0.55
        d.text((70, y + 5), str(label), fill="#304A45", font=font(27, True))
        d.rounded_rectangle((left, y, right, y + h), radius=14, fill="#E4ECEA")
        x = left + (right - left) * float(value) / max_value
        d.rounded_rectangle((left, y, x, y + h), radius=14, fill=palette[i % len(palette)])
        text = f"{value:.2f}{suffix}" if isinstance(value, float) else f"{value}{suffix}"
        d.text((min(x + 15, right - 125), y + 5), text, fill="#102723", font=font(27, True))
    img.save(path, quality=95)


def save_confusion(path: Path):
    matrix = metrics["normalized_confusion_matrix"]
    size = 980
    img = Image.new("RGB", (size, size), "#F7FAF9")
    d = ImageDraw.Draw(img)
    d.text((45, 30), "Confusion matrix chuẩn hóa (theo nhãn thật)", fill="#102723", font=font(38, True))
    origin_x, origin_y, cell = 235, 190, 155
    for i, label in enumerate(LABELS):
        d.text((origin_x + i * cell + 20, 135), label, fill="#304A45", font=font(22, True))
        d.text((35, origin_y + i * cell + 55), label, fill="#304A45", font=font(22, True))
    for r in range(4):
        for c in range(4):
            value = matrix[r][c]
            intensity = int(245 - value * 170)
            fill = (max(25, intensity - 35), intensity, max(40, intensity - 15))
            x, y = origin_x + c * cell, origin_y + r * cell
            d.rounded_rectangle((x, y, x + cell - 8, y + cell - 8), radius=14, fill=fill)
            color = "#FFFFFF" if value > 0.55 else "#102723"
            d.text((x + 40, y + 55), f"{value*100:.1f}%", fill=color, font=font(25, True))
    d.text((400, 850), "Dự đoán", fill="#304A45", font=font(25, True))
    d.text((35, 145), "Nhãn thật", fill="#304A45", font=font(20, True))
    img.save(path, quality=95)


def save_montage(path: Path):
    samples = []
    for item in e2e["samples"][:4]:
        source = item["source"]
        samples.append((item["expected_class"], ROOT / source))
    canvas = Image.new("RGB", (1400, 430), "#071412")
    d = ImageDraw.Draw(canvas)
    for index, (label, image_path) in enumerate(samples):
        with Image.open(image_path) as source:
            source = ImageOps.exif_transpose(source).convert("RGB")
            thumb = ImageOps.fit(source, (310, 300), method=Image.Resampling.LANCZOS)
        x = 25 + index * 345
        canvas.paste(thumb, (x, 25))
        d.rounded_rectangle((x, 340, x + 310, 400), radius=12, fill="#102723")
        d.text((x + 18, 353), label, fill="#2ED3A3", font=font(27, True))
    canvas.save(path, quality=93)


def save_architecture(path: Path):
    img = Image.new("RGB", (1500, 620), "#F7FAF9")
    d = ImageDraw.Draw(img)
    d.text((55, 40), "Kiến trúc giải pháp end-to-end", fill="#102723", font=font(44, True))
    boxes = [
        ("Manifest khóa", "group split\nkhông rò rỉ"),
        ("Notebook ML", "tf.data · EfficientNetB0\n2 pha huấn luyện"),
        ("Model artifact", "best_model.keras\nmetadata + metrics"),
        ("FastAPI", "validate · preprocess\n/predict · /health"),
        ("React UI", "upload · preview\nconfidence · 4 lớp"),
    ]
    x_positions = [45, 335, 625, 915, 1205]
    for i, ((title, subtitle), x) in enumerate(zip(boxes, x_positions)):
        d.rounded_rectangle((x, 190, x + 245, 450), radius=24, fill="#102723")
        d.text((x + 20, 225), title, fill="#2ED3A3", font=font(28, True))
        y = 300
        for line in subtitle.splitlines():
            d.text((x + 20, y), line, fill="#E9F3F0", font=font(22))
            y += 38
        if i < len(boxes) - 1:
            d.line((x + 250, 320, x + 280, 320), fill="#2ED3A3", width=8)
            d.polygon([(x + 280, 320), (x + 262, 307), (x + 262, 333)], fill="#2ED3A3")
    img.save(path, quality=95)


split_chart = ASSETS / "dataset_split.png"
experiment_chart = ASSETS / "experiment_comparison.png"
metric_chart = ASSETS / "test_metrics.png"
class_chart = ASSETS / "per_class_f1.png"
confusion_chart = ASSETS / "confusion_matrix.png"
montage = ASSETS / "class_samples.png"
architecture = ASSETS / "architecture.png"

save_bar_chart(
    split_chart,
    "Phân bố mẫu theo split",
    ["Train", "Validation", "Test"],
    [2205, 167, 180],
    max_value=2400,
)
experiments = training["experiments"]
save_bar_chart(
    experiment_chart,
    "So sánh validation macro-F1",
    ["Baseline RGB", "Grayscale (chọn)"],
    [experiments[0]["best_val_macro_f1"] * 100, experiments[1]["best_val_macro_f1"] * 100],
    max_value=80,
    suffix="%",
)
save_bar_chart(
    metric_chart,
    "Kết quả trên test set khóa (n=180)",
    ["Accuracy", "Macro precision", "Macro recall", "Macro F1"],
    [metrics["accuracy"] * 100, metrics["macro_precision"] * 100, metrics["macro_recall"] * 100, metrics["macro_f1"] * 100],
    max_value=80,
    suffix="%",
)
save_bar_chart(
    class_chart,
    "F1-score theo lớp",
    LABELS,
    [metrics["per_class_report"][label]["f1"] * 100 for label in LABELS],
    max_value=90,
    suffix="%",
)
save_confusion(confusion_chart)
save_montage(montage)
save_architecture(architecture)


# ------------------------------- DOCX ---------------------------------------
doc = Document()
section = doc.sections[0]
section.top_margin = Cm(2.2)
section.bottom_margin = Cm(2.0)
section.left_margin = Cm(2.5)
section.right_margin = Cm(2.2)

styles = doc.styles
styles["Normal"].font.name = "Arial"
styles["Normal"].font.size = Pt(11)
styles["Title"].font.name = "Arial"
styles["Title"].font.size = Pt(28)
styles["Title"].font.bold = True
for name, size, color in [("Heading 1", 18, GREEN), ("Heading 2", 14, "167A60"), ("Heading 3", 12, "304A45")]:
    styles[name].font.name = "Arial"
    styles[name].font.size = Pt(size)
    styles[name].font.bold = True
    styles[name].font.color.rgb = DRGB.from_string(color)


def set_cell_shading(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def add_page_break():
    doc.add_page_break()


def add_bullets(items, level=0):
    for item in items:
        p = doc.add_paragraph(style="List Bullet" if level == 0 else "List Bullet 2")
        p.add_run(item)


def add_table(headers, rows, widths=None):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, header in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = str(header)
        set_cell_shading(cell, PANEL)
        for run in cell.paragraphs[0].runs:
            run.font.color.rgb = DRGB.from_string(WHITE)
            run.font.bold = True
    for row in rows:
        cells = table.add_row().cells
        for i, value in enumerate(row):
            cells[i].text = str(value)
            cells[i].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    return table


title = doc.add_paragraph()
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
title.space_after = Pt(18)
r = title.add_run("HỆ THỐNG PHÂN LOẠI\nTÌNH TRẠNG BỆNH TÔM BẰNG AI")
r.bold = True
r.font.name = "Arial"
r.font.size = Pt(28)
r.font.color.rgb = DRGB.from_string("167A60")
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("BÁO CÁO TỔNG KẾT DỰ ÁN")
r.bold = True
r.font.size = Pt(18)
r.font.color.rgb = DRGB.from_string(GREEN)
doc.add_picture(str(montage), width=DInches(6.7))
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.add_run("Nhóm/Người thực hiện: ______________________________\n").bold = True
p.add_run("Giảng viên hướng dẫn: ______________________________\n")
p.add_run("Phiên bản model: 1.0.0  |  Ngày hoàn thiện: 07/11/2026")
add_page_break()

doc.add_heading("TÓM TẮT ĐIỀU HÀNH", level=1)
doc.add_paragraph(
    "Dự án xây dựng một hệ thống end-to-end hỗ trợ sàng lọc tình trạng bệnh tôm từ ảnh, gồm pipeline dữ liệu chống rò rỉ, "
    "mô hình transfer learning EfficientNetB0, dịch vụ FastAPI và giao diện React. Hệ thống phân loại bốn lớp theo đúng "
    "thứ tự index: BG, Healthy, WSSV và WSSV_BG. Mục tiêu là tạo công cụ tham khảo nhanh, có thể tái lập và triển khai web; "
    "không thay thế kết luận của chuyên gia thủy sản hoặc xét nghiệm chuyên môn."
)
add_table(
    ["Hạng mục", "Kết quả cuối"],
    [
        ("Dữ liệu", "3.149 ảnh kiểm kê; 2.552 ảnh trong manifest khóa; split theo group"),
        ("Mô hình chọn", "EfficientNetB0 + grayscale 3 kênh; val macro-F1 70,13%"),
        ("Test khóa", "Accuracy 64,44%; macro-F1 60,45%; ECE 7,95%"),
        ("Sản phẩm", "Notebook Run All, model .keras, FastAPI, React/Vite/TypeScript"),
        ("Kiểm thử", "Backend 9/9 pass; frontend 5/5 pass; build pass; E2E 5/5 request không lỗi"),
    ],
)
doc.add_paragraph(
    "Kết luận chính: hệ thống đã hoàn thiện chuỗi kỹ thuật từ dữ liệu đến demo web. Hiệu năng hiện tại đủ cho minh họa và "
    "sàng lọc tham khảo, nhưng macro-F1 60,45% và recall lớp BG 39,39% cho thấy chưa phù hợp để sử dụng như công cụ chẩn đoán độc lập."
)

doc.add_heading("MỤC LỤC NỘI DUNG", level=1)
for text in [
    "1. Mở đầu và tính cấp thiết", "2. Tổng quan và cơ sở lý thuyết", "3. Dữ liệu và kiểm soát rò rỉ",
    "4. Phương pháp, mô hình và kế hoạch thực hiện", "5. Kết quả mô hình", "6. Sản phẩm phần mềm và tích hợp",
    "7. Kiểm thử và demo end-to-end", "8. Đánh giá, bài học và hướng phát triển", "9. Kết luận",
    "Tài liệu tham khảo", "Phụ lục: API, tái lập và Q&A",
]:
    doc.add_paragraph(text)

add_page_break()
doc.add_heading("1. MỞ ĐẦU (GIỚI THIỆU DỰ ÁN)", level=1)
doc.add_heading("1.1 Tên dự án", level=2)
doc.add_paragraph("Hệ thống phân loại tình trạng bệnh tôm bằng trí tuệ nhân tạo — Shrimp Disease Classifier.")
doc.add_heading("1.2 Lý do chọn đề tài và tính cấp thiết", level=2)
add_bullets([
    "Bệnh trên tôm có thể gây thiệt hại lớn nếu phát hiện chậm; nhu cầu sàng lọc nhanh tại hiện trường là có thật.",
    "Đánh giá bằng mắt phụ thuộc kinh nghiệm và dễ nhầm khi biểu hiện của nhiều tình trạng tương tự nhau.",
    "Một công cụ AI trên web giúp chuẩn hóa bước tham khảo ban đầu, rút ngắn thời gian phản hồi và lưu lại xác suất thay vì chỉ trả một nhãn.",
    "Khoảng trống kỹ thuật cần giải quyết không chỉ là mô hình, mà còn gồm chống rò rỉ dữ liệu, quản lý phiên bản, API an toàn và UI dễ dùng.",
])
doc.add_heading("1.3 Mục tiêu dự án", level=2)
add_table(
    ["Mục tiêu", "Tiêu chí hoàn thành"],
    [
        ("Dữ liệu tái lập", "Manifest khóa, seed 42, split group 70/15/15, không trùng group/hash giữa split"),
        ("Mô hình 4 lớp", "Transfer learning pretrained; hai pha freeze/fine-tune; chọn theo validation macro-F1"),
        ("Đánh giá trung thực", "Test chỉ mở sau chọn model; báo cáo accuracy, macro metrics, per-class, confusion và calibration"),
        ("Sản phẩm chạy được", "Xuất model + metadata; FastAPI multipart; React UI; kiểm thử tự động và E2E"),
        ("Khả năng bàn giao", "Run All từ kernel sạch, tài liệu vận hành, artifact có SHA-256 và model version"),
    ],
)
doc.add_heading("1.4 Phạm vi và đối tượng", level=2)
doc.add_paragraph(
    "Phạm vi dữ liệu gồm bốn lớp ảnh BG, Healthy, WSSV và WSSV_BG. Đối tượng sử dụng là sinh viên/nghiên cứu viên, "
    "kỹ thuật viên hoặc người nuôi cần một công cụ tham khảo ban đầu. Hệ thống xử lý một ảnh JPG/JPEG/PNG mỗi request, "
    "giới hạn 10 MB, không đưa ra phác đồ điều trị và không thay thế xét nghiệm chuyên môn."
)

doc.add_heading("2. TỔNG QUAN VÀ CƠ SỞ LÝ THUYẾT", level=1)
doc.add_heading("2.1 Bài toán phân loại ảnh", level=2)
doc.add_paragraph(
    "Bài toán là phân loại đa lớp từ ảnh. Mạng CNN học đặc trưng về kết cấu, màu sắc và hình thái. Macro-F1 được dùng làm "
    "chỉ số chọn model vì nó cho trọng số ngang nhau cho từng lớp, phù hợp hơn accuracy khi số mẫu giữa các lớp không cân bằng."
)
doc.add_heading("2.2 Transfer learning và EfficientNetB0", level=2)
doc.add_paragraph(
    "EfficientNet sử dụng compound scaling để cân bằng độ sâu, độ rộng và độ phân giải. Dự án dùng EfficientNetB0 pretrained "
    "ImageNet nhằm tận dụng đặc trưng thị giác đã học. Quy trình gồm huấn luyện classifier khi backbone bị freeze, sau đó mở 30 "
    "layer cuối và fine-tune với learning rate 1e-5. Cách làm bám sát hướng dẫn transfer learning chính thức của TensorFlow."
)
doc.add_heading("2.3 Một số nguyên tắc kỹ thuật", level=2)
add_bullets([
    "Split ở cấp group thay vì cấp ảnh để các góc chụp và ảnh augment của cùng đối tượng không đi sang split khác.",
    "Validation dùng để chọn model; test được giữ nguyên và chỉ dùng đánh giá cuối.",
    "Macro-F1 checkpoint, EarlyStopping và ReduceLROnPlateau giảm nguy cơ chọn model theo accuracy hoặc epoch cuối.",
    "Threshold 0,60 chỉ điều khiển cờ low_confidence, không thay đổi nhãn argmax và không được tuning theo test.",
])

doc.add_heading("3. DỮ LIỆU VÀ KIỂM SOÁT RÒ RỈ", level=1)
doc.add_picture(str(montage), width=DInches(6.5))
doc.add_paragraph("Hình 1. Ví dụ ảnh original của bốn lớp trong test manifest.").alignment = WD_ALIGN_PARAGRAPH.CENTER
add_table(
    ["Chỉ tiêu", "Giá trị"],
    [
        ("Tổng ảnh kiểm kê", "3.149"), ("Ảnh hợp lệ / lỗi", "3.149 / 0"),
        ("Original / augmented", "1.149 / 2.000"), ("Ảnh trong manifest", "2.552"),
        ("Train / validation / test", "2.205 / 167 / 180"), ("Group train / validation / test", "292 / 62 / 62"),
        ("Ảnh augment bị loại khỏi holdout", "597"), ("Tập hash trùng chính xác", "31 tập / 62 file"),
    ],
)
doc.add_picture(str(split_chart), width=DInches(6.5))
doc.add_heading("3.1 Kiểm soát leakage", level=2)
add_bullets([
    "Nối các ảnh cùng semantic subject và exact duplicate vào canonical group trước khi split.",
    "Validation/test chỉ chứa ảnh original; augmented chỉ được phép thuộc train group.",
    "Assert một group và một SHA-256 chỉ xuất hiện ở một split.",
    "Class index được khóa theo thứ tự BG=0, Healthy=1, WSSV=2, WSSV_BG=3.",
])

doc.add_heading("4. PHƯƠNG PHÁP, CÔNG NGHỆ VÀ KẾ HOẠCH", level=1)
doc.add_picture(str(architecture), width=DInches(6.7))
doc.add_heading("4.1 Công nghệ", level=2)
add_table(
    ["Lớp", "Công nghệ", "Vai trò"],
    [
        ("Data/ML", "Python 3.12, TensorFlow 2.21, tf.data", "Audit, pipeline, training, evaluation"),
        ("Model", "EfficientNetB0 pretrained", "Backbone transfer learning 4 lớp"),
        ("Backend", "FastAPI, Pillow", "Upload multipart, validation, EXIF, RGB, inference"),
        ("Frontend", "React, Vite, TypeScript", "Drag/drop, preview, probability chart, cảnh báo"),
        ("Testing", "pytest, Vitest, E2E runner", "Contract, file lỗi, build, parity và API thật"),
    ],
)
doc.add_heading("4.2 Cấu hình huấn luyện", level=2)
add_table(
    ["Thông số", "Giá trị"],
    [
        ("Ảnh đầu vào", "224 × 224 × 3"), ("Batch size", "16"), ("Seed", "42"),
        ("Pha freeze", "tối đa 8 epoch, LR 1e-3"), ("Pha fine-tune", "30 layer cuối, tối đa 8 epoch, LR 1e-5"),
        ("Regularization", "Dropout 0,25; augmentation train-only"),
        ("Class weights", "Bật vì max/min train = 1,313 > 1,25"),
        ("Thiết bị lần chạy cuối", "CPU 12 luồng, float32, không GPU"),
    ],
)
doc.add_heading("4.3 Lộ trình và phân công theo vai trò", level=2)
add_table(
    ["Giai đoạn", "Đầu việc", "Vai trò phụ trách"],
    [
        ("1. Dữ liệu", "Inventory, hash, group split, manifest", "Data engineer"),
        ("2. Mô hình", "tf.data, baseline, cải tiến, fine-tune", "ML engineer"),
        ("3. Đánh giá/API", "Metrics, export, FastAPI, tests", "ML evaluation & backend"),
        ("4. Giao diện", "React UI, build, E2E, tài liệu demo", "Frontend & integration"),
    ],
)
doc.add_paragraph("Ghi chú: điền tên thành viên cụ thể vào cột vai trò nếu dự án được thực hiện theo nhóm.")

doc.add_heading("5. KẾT QUẢ MÔ HÌNH", level=1)
doc.add_heading("5.1 So sánh baseline và đúng một cải tiến", level=2)
doc.add_picture(str(experiment_chart), width=DInches(6.4))
delta = (experiments[1]["best_val_macro_f1"] - experiments[0]["best_val_macro_f1"]) * 100
doc.add_paragraph(
    f"Grayscale đạt validation macro-F1 70,13%, cao hơn baseline RGB 67,96% khoảng {delta:.2f} điểm phần trăm. "
    "Vì vậy grayscale được khóa làm model cuối. Hai thí nghiệm dùng cùng backbone, split, augmentation và lịch huấn luyện; "
    "điểm thay đổi duy nhất là color mode. Test không tham gia quyết định này."
)
doc.add_heading("5.2 Kết quả test khóa", level=2)
doc.add_picture(str(metric_chart), width=DInches(6.4))
add_table(
    ["Metric", "Giá trị"],
    [
        ("Accuracy", "64,44%"), ("Macro precision", "61,61%"), ("Macro recall", "60,35%"),
        ("Macro F1", "60,45%"), ("Log-loss", "0,8253"), ("ECE (10 bins)", "7,95%"),
    ],
)
doc.add_heading("5.3 Hiệu năng theo lớp", level=2)
doc.add_picture(str(class_chart), width=DInches(6.4))
rows = []
for label in LABELS:
    item = metrics["per_class_report"][label]
    rows.append((label, f"{item['precision']*100:.2f}%", f"{item['recall']*100:.2f}%", f"{item['f1']*100:.2f}%", item["support"]))
add_table(["Lớp", "Precision", "Recall", "F1", "Support"], rows)
doc.add_paragraph(
    "Healthy là lớp ổn định nhất (F1 77,94%, recall 84,13%). BG yếu nhất (F1 46,43%, recall 39,39%), cho thấy nhiều "
    "mẫu BG bị đẩy sang Healthy, WSSV hoặc WSSV_BG. WSSV và WSSV_BG cũng còn nhầm lẫn hai chiều do dấu hiệu hình ảnh gần nhau."
)
doc.add_heading("5.4 Confusion matrix và phân tích lỗi", level=2)
doc.add_picture(str(confusion_chart), width=DInches(5.7))
doc.add_paragraph(
    "Lỗi nổi bật là WSSV → WSSV_BG (13/50 mẫu) và BG → Healthy (9/33 mẫu). Danh sách high-confidence errors cho thấy "
    "một số dự đoán sai vẫn có confidence trên 0,9; vì vậy threshold 0,60 không thể thay thế calibration hoặc cơ chế OOD chuyên biệt."
)

doc.add_heading("6. SẢN PHẨM PHẦN MỀM VÀ TÍCH HỢP", level=1)
doc.add_heading("6.1 Artifact bàn giao", level=2)
add_bullets([
    "best_model.keras (~33,4 MB), SHA-256 được ghi trong metadata.",
    "model_metadata.json: model version, class order, input, preprocessing, threshold và metrics.",
    "metrics.json: kết quả test, per-class report, confusion matrix và high-confidence errors.",
    "Notebook Run All, FastAPI service, React/Vite/TypeScript frontend và automated tests.",
])
doc.add_heading("6.2 Backend FastAPI", level=2)
add_bullets([
    "GET /health trả trạng thái, model version và class names theo metadata.",
    "POST /predict nhận multipart; kiểm tra MIME/extension/nội dung, giới hạn dung lượng, sửa EXIF orientation và chuyển RGB.",
    "Response gồm predicted_class, confidence, probabilities đủ bốn lớp, low_confidence và model_version.",
    "Backend không hard-code class order hoặc đường dẫn tuyệt đối; artifact được resolve tương đối từ metadata.",
])
doc.add_heading("6.3 Frontend React", level=2)
add_bullets([
    "Kéo/thả hoặc chọn JPG/JPEG/PNG; kiểm tra dung lượng trước khi gọi API.",
    "Preview, loading, hủy/chọn lại, thông báo lỗi, probability bars đủ bốn lớp.",
    "Cảnh báo khi low_confidence=true và tuyên bố kết quả chỉ mang tính tham khảo.",
    "Responsive, focus-visible, aria-live, progressbar/meter và URL API qua VITE_API_URL.",
])

doc.add_heading("7. KIỂM THỬ VÀ DEMO END-TO-END", level=1)
add_table(
    ["Tầng", "Kết quả", "Phạm vi"],
    [
        ("Notebook", "Run All thành công", "Audit → train → test → export → fresh-process smoke"),
        ("Backend", "9/9 pass", "Health, parity, corrupt file, oversize, manifest và model thật"),
        ("Frontend", "5/5 pass", "Initial, invalid file, loading, success, server error"),
        ("Build", "Pass", "Vite production bundle 149,72 kB JS; gzip 48,71 kB"),
        ("E2E", "5/5 request không lỗi", "4 ảnh original theo lớp + 1 checkerboard OOD"),
    ],
)
latencies = [row["latency_ms"] for row in e2e["samples"]]
doc.add_paragraph(
    f"Cold start health trên CPU: {e2e['health']['latency_ms']/1000:.2f} giây. Latency inference sau khi model đã nạp: "
    f"trung bình {sum(latencies)/len(latencies):.0f} ms, khoảng {min(latencies):.0f}–{max(latencies):.0f} ms. "
    "Trong smoke subset 4 ảnh có nhãn, 2 ảnh đúng và 2 ảnh sai; đây chỉ là kiểm tra tích hợp, không thay thế kết quả test 180 ảnh. "
    "Ảnh checkerboard OOD được gắn low_confidence=true, phù hợp với mục tiêu cảnh báo nhưng chưa đủ để kết luận có khả năng phát hiện OOD tổng quát."
)

doc.add_heading("8. ĐÁNH GIÁ VÀ HƯỚNG PHÁT TRIỂN", level=1)
doc.add_heading("8.1 Ưu điểm", level=2)
add_bullets([
    "Pipeline chống leakage, manifest/hash/seed rõ ràng và có thể tái lập.",
    "So sánh thí nghiệm có kiểm soát; test không dùng để tuning.",
    "Chuỗi sản phẩm hoàn chỉnh từ model đến API/UI, có metadata và versioning.",
    "Validation đầu vào và kiểm thử tự động bao phủ các lỗi vận hành phổ biến.",
])
doc.add_heading("8.2 Hạn chế", level=2)
add_bullets([
    "Accuracy 64,44% và macro-F1 60,45% còn thấp cho ứng dụng chẩn đoán thực tế.",
    "Recall BG chỉ 39,39%; tồn tại high-confidence errors và nhầm WSSV với WSSV_BG.",
    "Dataset còn nhỏ, có thể chưa bao phủ giống tôm, giai đoạn bệnh, thiết bị, ánh sáng và môi trường nuôi khác nhau.",
    "Threshold 0,60 cố định; chưa tối ưu calibration/OOD trên một tập độc lập.",
    "Cold start CPU khoảng 12,7 giây; chưa benchmark tải đồng thời hoặc triển khai production có monitoring.",
])
doc.add_heading("8.3 Bài học kinh nghiệm", level=2)
add_bullets([
    "Chất lượng split và traceability quan trọng không kém việc chọn backbone.",
    "Macro-F1/per-class recall giúp phát hiện điểm yếu bị accuracy tổng che khuất.",
    "Preprocessing phải được đóng gói nhất quán từ notebook tới API.",
    "Model artifact, metadata, contract và test cần được thiết kế cùng nhau ngay từ đầu.",
])
doc.add_heading("8.4 Hướng phát triển", level=2)
add_table(
    ["Ưu tiên", "Hướng phát triển", "Kết quả kỳ vọng"],
    [
        ("P0", "Thu thập thêm ảnh thực địa, nhiều ao/thiết bị; chuyên gia xác minh nhãn", "Giảm domain shift và label noise"),
        ("P0", "Phân tích BG và WSSV↔WSSV_BG; hard-example mining có kiểm soát", "Tăng recall các lớp yếu"),
        ("P1", "Temperature scaling và bộ OOD validation độc lập", "Confidence đáng tin cậy hơn"),
        ("P1", "Thử ConvNeXt/EfficientNetV2, ensemble hoặc multi-view", "Cải thiện macro-F1"),
        ("P2", "TFLite/ONNX, warm-up, batching, cache và GPU serving", "Giảm latency/cold start"),
        ("P2", "Monitoring drift, feedback chuyên gia và model registry", "Vận hành có kiểm soát"),
    ],
)

doc.add_heading("9. KẾT LUẬN", level=1)
doc.add_paragraph(
    "Dự án đã chứng minh khả năng xây dựng một hệ thống AI phân loại ảnh tôm hoàn chỉnh, tái lập và có thể demo trên web. "
    "Giá trị cốt lõi nằm ở chuỗi kỹ thuật đồng bộ — dữ liệu chống leakage, model versioned, API an toàn, UI rõ ràng và test tự động. "
    "Kết quả hiện tại phù hợp cho học tập, nghiên cứu và sàng lọc tham khảo; cần thêm dữ liệu và đánh giá thực địa trước khi sử dụng trong quyết định chuyên môn."
)

doc.add_heading("TÀI LIỆU THAM KHẢO", level=1)
references = [
    "[1] Tan, M. & Le, Q. V. (2019). EfficientNet: Rethinking Model Scaling for Convolutional Neural Networks. PMLR 97:6105–6114. https://proceedings.mlr.press/v97/tan19a.html",
    "[2] TensorFlow. Transfer learning & fine-tuning guide. https://www.tensorflow.org/guide/keras/transfer_learning",
    "[3] FastAPI. Request Files / UploadFile documentation. https://fastapi.tiangolo.com/tutorial/request-files/",
    "[4] Vite. Environment Variables and Modes. https://vite.dev/guide/env-and-mode",
    "[5] Artifact nội bộ dự án: stats.json, training_metadata.json, metrics.json, model_metadata.json và e2e_results.json.",
]
for ref in references:
    doc.add_paragraph(ref)

doc.add_heading("PHỤ LỤC A — HỢP ĐỒNG API", level=1)
doc.add_paragraph("POST /predict — multipart field `file`")
doc.add_paragraph(
    '{"predicted_class":"Healthy","confidence":0.82,"probabilities":{"BG":0.05,"Healthy":0.82,"WSSV":0.08,"WSSV_BG":0.05},"low_confidence":false,"model_version":"1.0.0"}'
)
doc.add_heading("PHỤ LỤC B — QUY TRÌNH TÁI LẬP", level=1)
add_bullets([
    "Chọn Python 3.12 và cài requirements-api.txt.",
    "Restart Kernel and Run All shrimp_disease_classifier.ipynb.",
    "Chạy pytest tests -v; chạy npm test và npm run build trong frontend.",
    "Khởi động uvicorn app:app; chạy scripts/e2e_api.py và kiểm tra report status=passed.",
])
doc.add_heading("PHỤ LỤC C — CÂU HỎI PHẢN BIỆN GỢI Ý", level=1)
qa = [
    ("Vì sao dùng macro-F1?", "Để mỗi lớp có trọng số ngang nhau; accuracy có thể che khuất lớp BG yếu."),
    ("Vì sao grayscale tốt hơn RGB?", "Trên validation khóa, grayscale tăng 2,17 điểm macro-F1; có thể giảm nhiễu màu/ánh sáng, nhưng đây là suy luận cần kiểm chứng thêm."),
    ("Vì sao không tuning theo test?", "Để giữ ước lượng tổng quát hóa trung thực; model chỉ được chọn bằng validation."),
    ("64,44% có đủ triển khai?", "Chưa đủ cho chẩn đoán độc lập; chỉ phù hợp demo/sàng lọc tham khảo và cần human-in-the-loop."),
    ("Rủi ro lớn nhất?", "Domain shift, label noise, high-confidence errors và recall BG thấp."),
    ("Bước cải thiện ưu tiên?", "Mở rộng dữ liệu thực địa có nhãn chuyên gia và phân tích lỗi theo lớp/điều kiện chụp."),
]
add_table(["Câu hỏi", "Ý trả lời"], qa)

for section in doc.sections:
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    footer.add_run("Shrimp Disease Classifier · Báo cáo dự án · Model v1.0.0")

report_path = OUT / "Bao_cao_du_an_phan_loai_benh_tom.docx"
doc.save(report_path)


# ------------------------------- PPTX ---------------------------------------
prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)


def set_bg(slide, color=DARK):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = RGBColor.from_string(color)


def add_text(slide, text, x, y, w, h, size=24, color=WHITE, bold=False, align=PP_ALIGN.LEFT):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.name = "Arial"
    run.font.size = PPt(size)
    run.font.bold = bold
    run.font.color.rgb = RGBColor.from_string(color)
    return box


def add_title(slide, title, number=None):
    if number is not None:
        add_text(slide, f"{number:02d}", 0.5, 0.35, 0.7, 0.42, 16, GREEN, True)
    add_text(slide, title, 1.15 if number is not None else 0.6, 0.25, 11.6, 0.68, 27, WHITE, True)
    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.6), Inches(1.02), Inches(12.1), Inches(0.035))
    line.fill.solid(); line.fill.fore_color.rgb = RGBColor.from_string("25453E"); line.line.fill.background()


def add_footer(slide, text="Kết quả tham khảo · Không thay thế chẩn đoán chuyên môn"):
    add_text(slide, text, 0.6, 7.02, 12.0, 0.28, 10, MUTED, False, PP_ALIGN.RIGHT)


def bullet_list(slide, items, x, y, w, h, size=20, color=WHITE):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.clear(); tf.word_wrap = True
    for index, item in enumerate(items):
        p = tf.paragraphs[0] if index == 0 else tf.add_paragraph()
        p.text = item
        p.level = 0
        p.font.name = "Arial"; p.font.size = PPt(size); p.font.color.rgb = RGBColor.from_string(color)
        p.space_after = PPt(12)
        p.text = "•  " + item
    return box


def card(slide, x, y, w, h, title, value, accent=GREEN, subtitle=None):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid(); shape.fill.fore_color.rgb = RGBColor.from_string(PANEL)
    shape.line.color.rgb = RGBColor.from_string("285047")
    add_text(slide, title.upper(), x + .18, y + .13, w - .36, .3, 10, MUTED, True)
    add_text(slide, value, x + .18, y + .45, w - .36, .55, 25, accent, True)
    if subtitle:
        add_text(slide, subtitle, x + .18, y + 1.0, w - .36, .36, 10, MUTED)


def picture(slide, path, x, y, w, h=None):
    return slide.shapes.add_picture(str(path), Inches(x), Inches(y), width=Inches(w), height=Inches(h) if h else None)


def new_slide(title, number):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide)
    add_title(slide, title, number)
    add_footer(slide)
    return slide


# 1
slide = prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide)
picture(slide, montage, 0, 0, 13.333, 4.08)
overlay = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(3.25), Inches(13.333), Inches(4.25))
overlay.fill.solid(); overlay.fill.fore_color.rgb = RGBColor.from_string(DARK); overlay.fill.transparency = 6; overlay.line.fill.background()
add_text(slide, "HỆ THỐNG PHÂN LOẠI\nTÌNH TRẠNG BỆNH TÔM BẰNG AI", .75, 3.55, 11.9, 1.45, 31, WHITE, True)
add_text(slide, "ĐỒ ÁN TỐT NGHIỆP / BÁO CÁO BẢO VỆ", .78, 5.25, 7.2, .45, 15, GREEN, True)
add_text(slide, "Người thực hiện: ____________________    |    GVHD: ____________________", .78, 6.12, 11.3, .45, 13, MUTED)
add_footer(slide, "Model v1.0.0 · 07/11/2026")

# 2
slide = new_slide("Bài toán & tính cấp thiết", 2)
card(slide, .7, 1.4, 3.7, 1.55, "Vấn đề", "Phát hiện chậm", RED, "Thiệt hại tăng khi xử lý muộn")
card(slide, 4.8, 1.4, 3.7, 1.55, "Khoảng trống", "Đánh giá chủ quan", YELLOW, "Phụ thuộc kinh nghiệm người quan sát")
card(slide, 8.9, 1.4, 3.7, 1.55, "Cơ hội", "AI sàng lọc nhanh", GREEN, "Trả nhãn + xác suất trên web")
bullet_list(slide, [
    "Cần một chuỗi giải pháp hoàn chỉnh, không chỉ một model trong notebook.",
    "Kết quả phải tái lập, chống rò rỉ và có cảnh báo độ tin cậy thấp.",
    "Định vị: công cụ tham khảo ban đầu — không thay thế chuyên gia/xét nghiệm.",
], .9, 3.45, 11.6, 2.7, 21)

# 3
slide = new_slide("Mục tiêu, phạm vi & đối tượng", 3)
bullet_list(slide, [
    "Phân loại 4 lớp: BG · Healthy · WSSV · WSSV_BG.",
    "Transfer learning, hai pha huấn luyện; chọn model bằng validation macro-F1.",
    "Giữ test nguyên vẹn; xuất model + metadata + metrics có version.",
    "FastAPI multipart và React UI responsive, accessible cơ bản.",
    "Đối tượng: nghiên cứu/học tập, kỹ thuật viên và người nuôi cần sàng lọc tham khảo.",
], .75, 1.35, 7.4, 4.9, 21)
card(slide, 8.55, 1.45, 3.8, 1.45, "Input", "224 × 224 × 3", GREEN)
card(slide, 8.55, 3.15, 3.8, 1.45, "Upload", "JPG / JPEG / PNG", BLUE)
card(slide, 8.55, 4.85, 3.8, 1.45, "Threshold", "0,60", YELLOW, "Gắn cờ low_confidence")

# 4
slide = new_slide("Giải pháp end-to-end", 4)
picture(slide, architecture, .55, 1.35, 12.25, 5.05)

# 5
slide = new_slide("Dữ liệu: audit trước khi train", 5)
picture(slide, montage, .75, 1.3, 7.1, 2.18)
card(slide, 8.25, 1.35, 1.95, 1.38, "Kiểm kê", "3.149", GREEN, "ảnh hợp lệ")
card(slide, 10.45, 1.35, 1.95, 1.38, "Manifest", "2.552", BLUE, "ảnh dùng")
card(slide, 8.25, 3.0, 1.95, 1.38, "Original", "1.149", YELLOW)
card(slide, 10.45, 3.0, 1.95, 1.38, "Augmented", "2.000", "8A75D1")
bullet_list(slide, [
    "31 tập hash trùng chính xác (62 file) được nối group trước split.",
    "597 ảnh augment của holdout bị loại có chủ đích.",
], .85, 4.15, 7.0, 1.6, 17)

# 6
slide = new_slide("Split chống rò rỉ", 6)
picture(slide, split_chart, .7, 1.25, 7.35, 4.0)
bullet_list(slide, [
    "Stratified group split ≈ 70/15/15, seed 42.",
    "Một subject/group chỉ thuộc một split.",
    "Một SHA-256 chỉ thuộc một split.",
    "Validation/test chỉ chứa ảnh original.",
    "Test: 180 ảnh / 62 group — không dùng chọn model.",
], 8.35, 1.45, 4.15, 4.7, 18)

# 7
slide = new_slide("Phương pháp mô hình", 7)
card(slide, .75, 1.35, 3.7, 1.48, "Backbone", "EfficientNetB0", GREEN, "pretrained ImageNet")
card(slide, 4.8, 1.35, 3.7, 1.48, "Pha 1", "Freeze backbone", BLUE, "LR 1e-3 · tối đa 8 epoch")
card(slide, 8.85, 1.35, 3.7, 1.48, "Pha 2", "Fine-tune 30 layer", YELLOW, "LR 1e-5 · tối đa 8 epoch")
bullet_list(slide, [
    "tf.data decode JPEG/PNG · resize bilinear · augmentation chỉ train.",
    "Checkpoint theo validation macro-F1; EarlyStopping; ReduceLROnPlateau.",
    "Class weights được bật do tỷ lệ lớp train 1,313 > ngưỡng 1,25.",
    "Chạy cuối trên CPU 12 luồng, float32; tổng thời gian hai thí nghiệm ≈ 40,2 phút.",
], .9, 3.4, 11.6, 2.5, 19)

# 8
slide = new_slide("Thí nghiệm có kiểm soát", 8)
add_text(slide, "BASELINE", .85, 1.4, 2.2, .4, 13, MUTED, True)
add_text(slide, "RGB", .85, 1.85, 3.5, .8, 35, WHITE, True)
add_text(slide, "CẢI TIẾN DUY NHẤT", 7.0, 1.4, 3.4, .4, 13, MUTED, True)
add_text(slide, "Grayscale → 3 kênh", 7.0, 1.85, 5.1, .8, 35, GREEN, True)
arrow = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(5.35), Inches(2.0), Inches(1.0), Inches(.65))
arrow.fill.solid(); arrow.fill.fore_color.rgb = RGBColor.from_string(GREEN); arrow.line.fill.background()
bullet_list(slide, ["Cùng EfficientNetB0", "Cùng split/seed", "Cùng augmentation", "Cùng lịch training"], .9, 3.15, 4.0, 2.2, 18)
bullet_list(slide, ["Giảm phụ thuộc màu/ánh sáng", "So sánh bằng validation", "Test chưa được mở", "Không triển khai FGSM giả"], 7.05, 3.15, 4.5, 2.2, 18)

# 9
slide = new_slide("Kết quả chọn model", 9)
picture(slide, experiment_chart, .7, 1.3, 7.4, 4.0)
card(slide, 8.55, 1.45, 3.75, 1.55, "Baseline RGB", "67,96%", BLUE, "validation macro-F1")
card(slide, 8.55, 3.25, 3.75, 1.55, "Grayscale", "70,13%", GREEN, "+2,17 điểm phần trăm")
add_text(slide, "→ KHÓA MODEL GRAYSCALE", 8.6, 5.25, 3.7, .55, 17, GREEN, True, PP_ALIGN.CENTER)

# 10
slide = new_slide("Đánh giá chính thức trên test khóa", 10)
picture(slide, metric_chart, .55, 1.25, 7.7, 4.1)
card(slide, 8.6, 1.35, 3.7, 1.35, "Test samples", "180", WHITE)
card(slide, 8.6, 2.95, 3.7, 1.35, "Log-loss", "0,8253", YELLOW)
card(slide, 8.6, 4.55, 3.7, 1.35, "ECE · 10 bins", "7,95%", BLUE)

# 11
slide = new_slide("Nhìn theo từng lớp", 11)
picture(slide, class_chart, .55, 1.25, 7.55, 4.15)
bullet_list(slide, [
    "Healthy: tốt nhất — F1 77,94%, recall 84,13%.",
    "WSSV: F1 63,92%.",
    "WSSV_BG: F1 53,52%.",
    "BG: yếu nhất — F1 46,43%, recall 39,39%.",
], 8.35, 1.45, 4.1, 3.6, 18)
add_text(slide, "Accuracy tổng chưa phản ánh đầy đủ lớp BG yếu.", 8.45, 5.25, 3.8, .7, 15, YELLOW, True)

# 12
slide = new_slide("Confusion matrix & lỗi trọng yếu", 12)
picture(slide, confusion_chart, .65, 1.15, 5.9, 5.9)
bullet_list(slide, [
    "WSSV → WSSV_BG: 13/50 mẫu.",
    "BG → Healthy: 9/33 mẫu.",
    "Có dự đoán sai confidence > 0,90.",
    "Threshold 0,60 không loại bỏ mọi lỗi tự tin cao.",
    "Ưu tiên: dữ liệu BG và phân biệt WSSV/WSSV_BG.",
], 7.0, 1.55, 5.25, 4.2, 18)

# 13
slide = new_slide("Backend & hợp đồng inference", 13)
card(slide, .75, 1.4, 3.65, 1.5, "GET /health", "status · version · classes", GREEN)
card(slide, 4.83, 1.4, 3.65, 1.5, "POST /predict", "multipart image", BLUE)
card(slide, 8.9, 1.4, 3.65, 1.5, "Response", "4 probabilities", YELLOW)
bullet_list(slide, [
    "Validate JPG/JPEG/PNG và giới hạn 10 MB.",
    "EXIF transpose → RGB → resize 224×224 → cùng preprocessing.",
    "Không hard-code class order hoặc đường dẫn model.",
    "predicted_class · confidence · low_confidence · model_version.",
], .9, 3.4, 11.6, 2.4, 19)

# 14
slide = new_slide("Frontend & trải nghiệm demo", 14)
bullet_list(slide, [
    "Drag/drop + chọn file; preview trước khi gửi.",
    "Loading, hủy/chọn lại, thông báo lỗi rõ ràng.",
    "Biểu đồ xác suất đủ bốn lớp và cảnh báo low confidence.",
    "Responsive, aria-live, progressbar/meter, focus-visible.",
    "VITE_API_URL — không hard-code localhost trong component.",
], .8, 1.35, 6.0, 4.6, 20)
card(slide, 7.4, 1.45, 4.9, 1.4, "Thông điệp UI", "Kết quả tham khảo", GREEN, "không thay thế chẩn đoán chuyên môn")
card(slide, 7.4, 3.2, 2.25, 1.35, "Test", "5/5 pass", BLUE)
card(slide, 9.95, 3.2, 2.35, 1.35, "Build", "PASS", GREEN)
card(slide, 7.4, 4.9, 4.9, 1.35, "Bundle JS", "149,72 kB · gzip 48,71 kB", YELLOW)

# 15
slide = new_slide("Kiểm thử & E2E thật", 15)
card(slide, .7, 1.35, 2.85, 1.45, "Notebook", "Run All", GREEN, "train · export · smoke")
card(slide, 3.75, 1.35, 2.85, 1.45, "Backend", "9 / 9", GREEN, "pytest")
card(slide, 6.8, 1.35, 2.85, 1.45, "Frontend", "5 / 5", GREEN, "Vitest")
card(slide, 9.85, 1.35, 2.85, 1.45, "E2E", "5 / 5 request", GREEN, "không lỗi")
bullet_list(slide, [
    f"Cold start model trên CPU: {e2e['health']['latency_ms']/1000:.2f} giây.",
    f"Inference warm: trung bình {sum(latencies)/len(latencies):.0f} ms ({min(latencies):.0f}–{max(latencies):.0f} ms).",
    "Smoke 4 ảnh có nhãn: 2 đúng / 2 sai — không phải benchmark thống kê.",
    "Checkerboard OOD: low_confidence=true.",
], 1.0, 3.35, 11.2, 2.2, 19)

# 16
slide = new_slide("Điểm nổi bật so với cách làm ban đầu", 16)
add_text(slide, "TRƯỚC", .8, 1.25, 4.8, .5, 15, RED, True)
bullet_list(slide, [
    "Split ở cấp ảnh — nguy cơ leakage", "Chỉ quét một định dạng", "Ép dùng nhiều GPU",
    "Model chưa version hóa", "Chưa có API/UI/test tích hợp",
], .8, 1.75, 5.1, 3.8, 18, MUTED)
add_text(slide, "HIỆN TẠI", 7.1, 1.25, 4.8, .5, 15, GREEN, True)
bullet_list(slide, [
    "Group/hash split được audit", "Decode JPEG/PNG", "CPU / 1 GPU / multi-GPU",
    "Model + metadata + metrics + SHA-256", "FastAPI + React + automated E2E",
], 7.1, 1.75, 5.2, 3.8, 18)

# 17
slide = new_slide("Ưu điểm & hạn chế", 17)
add_text(slide, "ƯU ĐIỂM", .8, 1.25, 4.8, .5, 15, GREEN, True)
bullet_list(slide, [
    "Tái lập và chống leakage", "Test không dùng tuning", "End-to-end có versioning",
    "Validation input và test tự động", "Demo web chạy thực tế",
], .8, 1.75, 5.2, 3.9, 18)
add_text(slide, "HẠN CHẾ", 7.05, 1.25, 4.8, .5, 15, YELLOW, True)
bullet_list(slide, [
    "Macro-F1 60,45%", "Recall BG 39,39%", "High-confidence errors",
    "Chưa đủ dữ liệu thực địa", "Cold start CPU 12,7 giây",
], 7.05, 1.75, 5.25, 3.9, 18)

# 18
slide = new_slide("Bài học kinh nghiệm", 18)
bullet_list(slide, [
    "1. Data split và traceability quan trọng không kém backbone.",
    "2. Macro-F1/per-class recall phơi bày điểm yếu accuracy không thấy.",
    "3. Preprocessing phải nhất quán từ notebook đến API.",
    "4. Model, metadata, contract và test cần thiết kế cùng nhau.",
    "5. Demo chạy được chưa đồng nghĩa model đủ an toàn để chẩn đoán.",
], 1.0, 1.4, 11.2, 4.8, 22)

# 19
slide = new_slide("Hướng phát triển", 19)
roadmap = [
    ("P0", "Dữ liệu thực địa + nhãn chuyên gia", GREEN),
    ("P0", "Tập trung BG & WSSV↔WSSV_BG", GREEN),
    ("P1", "Calibration + OOD validation", BLUE),
    ("P1", "Backbone/ensemble/multi-view", BLUE),
    ("P2", "TFLite/ONNX + warm-up serving", YELLOW),
    ("P2", "Monitoring drift + feedback loop", YELLOW),
]
for i, (priority, text, color) in enumerate(roadmap):
    y = 1.35 + i * .82
    add_text(slide, priority, .85, y, .75, .48, 13, color, True, PP_ALIGN.CENTER)
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(1.75), Inches(y-.02), Inches(10.55), Inches(.58))
    shape.fill.solid(); shape.fill.fore_color.rgb = RGBColor.from_string(PANEL); shape.line.color.rgb = RGBColor.from_string("285047")
    add_text(slide, text, 2.05, y, 9.9, .48, 18, WHITE, True)

# 20
slide = new_slide("Kết luận", 20)
add_text(slide, "ĐÃ HOÀN THÀNH", .75, 1.35, 4.0, .45, 13, GREEN, True)
add_text(slide, "Dữ liệu → Model → API → Web → E2E", .75, 1.85, 11.9, .8, 34, WHITE, True)
bullet_list(slide, [
    "Một hệ thống AI hoàn chỉnh, tái lập và có thể trình diễn.",
    "Giá trị chính: quy trình kỹ thuật minh bạch + artifact có thể bàn giao.",
    "Hiệu năng hiện tại phù hợp sàng lọc tham khảo; chưa thay thế chuyên gia.",
], .9, 3.2, 11.4, 2.45, 21)
add_text(slide, "Xin trân trọng cảm ơn Hội đồng và Giảng viên hướng dẫn.", .9, 5.95, 11.5, .5, 16, GREEN, True, PP_ALIGN.CENTER)

# 21
slide = prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide)
add_text(slide, "Q&A", .7, 1.55, 11.9, 1.15, 54, GREEN, True, PP_ALIGN.CENTER)
add_text(slide, "CÂU HỎI & PHẢN BIỆN", .7, 2.85, 11.9, .6, 20, WHITE, True, PP_ALIGN.CENTER)
add_text(slide, "Cảm ơn Hội đồng, Giảng viên hướng dẫn và quý vị đã lắng nghe.", 1.2, 4.2, 10.9, .7, 18, MUTED, False, PP_ALIGN.CENTER)
add_text(slide, "Shrimp Disease Classifier · Model v1.0.0", 1.2, 5.6, 10.9, .5, 14, WHITE, True, PP_ALIGN.CENTER)

slides_path = OUT / "Slide_bao_ve_du_an_phan_loai_benh_tom.pptx"
prs.save(slides_path)

print(json.dumps({
    "report": str(report_path),
    "slides": str(slides_path),
    "report_bytes": report_path.stat().st_size,
    "slides_bytes": slides_path.stat().st_size,
    "slides_count": len(prs.slides),
}, ensure_ascii=False, indent=2))
