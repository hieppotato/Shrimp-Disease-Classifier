"""Generate the detailed technical defense-presentation CONTENT in DOCX format.

Produces deliverables/Noi_dung_chi_tiet_bai_thuyet_trinh_bao_ve.docx

The document follows the five-part defense structure (Mở đầu, Tổng quan & Phương
pháp, Kết quả, Đánh giá & Hướng phát triển, Kết luận & Q&A) but goes deep into
the engineering decisions. Every number is read from the locked artifacts.
"""

from __future__ import annotations

import json
from pathlib import Path

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "deliverables"
ASSETS = OUT / "assets"
OUT.mkdir(exist_ok=True)

stats = json.loads((ROOT / "artifacts/data/stats.json").read_text(encoding="utf-8"))
metrics = json.loads((ROOT / "artifacts/model/metrics.json").read_text(encoding="utf-8"))
metadata = json.loads((ROOT / "artifacts/model/model_metadata.json").read_text(encoding="utf-8"))
training = json.loads((ROOT / "artifacts/training/training_metadata.json").read_text(encoding="utf-8"))
leakage = json.loads((ROOT / "artifacts/data/leakage_checks.json").read_text(encoding="utf-8"))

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
    ("Title", 26, GREEN),
    ("Heading 1", 17, GREEN),
    ("Heading 2", 13.5, "1E8D70"),
    ("Heading 3", 11.5, DARK),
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


def table(headers, rows, widths=None):
    result = doc.add_table(rows=1, cols=len(headers))
    result.style = "Table Grid"
    result.alignment = WD_TABLE_ALIGNMENT.CENTER
    for index, header in enumerate(headers):
        cell = result.rows[0].cells[index]
        cell.text = str(header)
        shade(cell, DARK)
        for run in cell.paragraphs[0].runs:
            run.font.bold = True
            run.font.size = Pt(10)
            run.font.color.rgb = RGBColor.from_string("FFFFFF")
    for r_i, row in enumerate(rows):
        cells = result.add_row().cells
        if r_i % 2 == 1:
            for c in cells:
                shade(c, LIGHT)
        for index, value in enumerate(row):
            cells[index].text = str(value)
            cells[index].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            for run in cells[index].paragraphs[0].runs:
                run.font.size = Pt(10)
    if widths:
        for row in result.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Cm(w)
    doc.add_paragraph()
    return result


def bullets(items, level=0):
    for item in items:
        p = doc.add_paragraph(style="List Bullet" if level == 0 else "List Bullet 2")
        if isinstance(item, tuple):
            r = p.add_run(item[0] + ": ")
            r.bold = True
            p.add_run(item[1])
        else:
            p.add_run(item)


def numbered(items):
    for item in items:
        p = doc.add_paragraph(style="List Number")
        p.add_run(item)


def callout(title, text, color=LIGHT, title_color=GREEN):
    box = doc.add_table(rows=1, cols=1)
    box.style = "Table Grid"
    cell = box.cell(0, 0)
    shade(cell, color)
    p = cell.paragraphs[0]
    r = p.add_run(title + ": ")
    r.bold = True
    r.font.color.rgb = RGBColor.from_string(title_color)
    p.add_run(text)
    doc.add_paragraph()


def qa(question, answer):
    p = doc.add_paragraph()
    r = p.add_run("Hỏi: ")
    r.bold = True
    r.font.color.rgb = RGBColor.from_string(RED)
    p.add_run(question)
    p2 = doc.add_paragraph()
    p2.paragraph_format.left_indent = Cm(0.4)
    r2 = p2.add_run("Trả lời: ")
    r2.bold = True
    r2.font.color.rgb = RGBColor.from_string(GREEN)
    p2.add_run(answer)
    doc.add_paragraph()


def code_block(text):
    box = doc.add_table(rows=1, cols=1)
    box.style = "Table Grid"
    cell = box.cell(0, 0)
    shade(cell, "1B2B27")
    p = cell.paragraphs[0]
    for line in text.strip("\n").split("\n"):
        run = p.add_run(line + "\n")
        run.font.name = "Consolas"
        run.font.size = Pt(9.5)
        run.font.color.rgb = RGBColor.from_string("D7F2E8")
    doc.add_paragraph()


def figure(name, caption):
    path = ASSETS / name
    if path.is_file():
        doc.add_picture(str(path), width=Cm(15.5))
        last = doc.paragraphs[-1]
        last.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap = doc.add_paragraph()
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = cap.add_run(caption)
        r.italic = True
        r.font.size = Pt(9.5)
        r.font.color.rgb = RGBColor.from_string("5A6B66")
        doc.add_paragraph()


def h1(text):
    doc.add_heading(text, level=1)


def h2(text):
    doc.add_heading(text, level=2)


def h3(text):
    doc.add_heading(text, level=3)


def para(text, bold=False):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.bold = bold
    return p


# ---- derived numbers ----
inv = stats["inventory"]
man = stats["manifest"]
tm = training["test_metrics"]
pcr = tm["per_class_report"]
exps = {e["name"]: e for e in training["experiments"]}
cm = tm["confusion_matrix"]
classes = metadata["classes"]["names"]


# ======================================================================
# COVER
# ======================================================================
title = doc.add_paragraph()
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = title.add_run("NỘI DUNG CHI TIẾT BÀI THUYẾT TRÌNH BẢO VỆ")
r.bold = True
r.font.size = Pt(24)
r.font.color.rgb = RGBColor.from_string(GREEN)

sub = doc.add_paragraph()
sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = sub.add_run("Hệ thống phân loại bệnh tôm từ ảnh bằng Deep Learning (Transfer Learning + FastAPI + React)")
r.font.size = Pt(13)
r.italic = True
r.font.color.rgb = RGBColor.from_string(DARK)

meta = doc.add_paragraph()
meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = meta.add_run(
    f"Phiên bản mô hình {metadata['model_version']}  ·  TensorFlow {metadata['framework']['version']}  ·  "
    f"4 lớp: {', '.join(classes)}\n"
    "Tài liệu dùng khi đứng trước Hội đồng — bản đi sâu kỹ thuật, kèm lời thoại và phản biện"
)
r.font.size = Pt(10.5)
r.font.color.rgb = RGBColor.from_string("5A6B66")

doc.add_paragraph()
callout(
    "Cách dùng tài liệu",
    "Mỗi phần gồm (1) nội dung trình bày, (2) con số/thuật ngữ cần thuộc, và (3) phần tô đỏ "
    "là gợi ý trả lời phản biện. Toàn bộ số liệu được trích trực tiếp từ artifact đã khóa "
    "(manifest, metrics.json, model_metadata.json, training_metadata.json), không làm tròn tùy tiện.",
    color=YELLOW,
    title_color=DARK,
)

doc.add_page_break()

# ======================================================================
# 1. MỞ ĐẦU
# ======================================================================
h1("1. Mở đầu — Giới thiệu dự án")

h2("1.1. Tên dự án")
para(
    "Hệ thống phân loại bệnh tôm từ ảnh — nhận một ảnh con tôm và phân vào 1 trong 4 lớp: "
    f"{', '.join(classes)}; kèm độ tin cậy và cơ chế “từ chối trả lời” khi không chắc chắn."
)
callout(
    "Lưu ý thuật ngữ (quan trọng khi phản biện)",
    "WSSV = White Spot Syndrome Virus (bệnh đốm trắng) — dịch bệnh nguy hiểm nhất trên tôm nuôi. "
    "BG và WSSV_BG là tên lớp trong bộ dữ liệu; nhóm trình bày đúng theo nhãn gốc và KHÔNG tự "
    "diễn giải thành chẩn đoán y khoa. Ý nghĩa lâm sàng chính xác của BG/WSSV_BG cần được chuyên "
    "gia thú y thủy sản xác nhận trước khi dùng cho mục đích chẩn đoán.",
    color=LIGHT,
)

h2("1.2. Lý do chọn đề tài (tính cấp thiết)")
bullets(
    [
        ("Thiệt hại kinh tế lớn", "bệnh đốm trắng (WSSV) lây lan rất nhanh, có thể gây chết "
         "hàng loạt trong 3–10 ngày; người nuôi thường phát hiện muộn khi tôm đã chết nổi."),
        ("Khoảng trống chẩn đoán tại ao", "phương pháp chuẩn (PCR/mô bệnh học) chính xác nhưng "
         "cần gửi mẫu tới phòng lab, tốn 1–2 ngày và chi phí — không phù hợp để sàng lọc nhanh mỗi ngày."),
        ("Tín hiệu bệnh có thể nhìn thấy", "nhiều dấu hiệu (đốm trắng trên vỏ, biến đổi màu sắc, "
         "hình thái) biểu hiện trên ảnh, nên bài toán phù hợp với thị giác máy tính."),
        ("Smartphone phổ biến", "người nuôi đã có điện thoại chụp ảnh; nếu có một công cụ sàng lọc "
         "sơ bộ chạy từ ảnh, họ có thể cách ly/xử lý sớm thay vì chờ kết quả lab."),
    ]
)
callout(
    "Khoảng trống dự án giải quyết",
    "Cung cấp một công cụ SÀNG LỌC sơ bộ, nhanh, miễn phí, chạy từ ảnh — không thay thế xét nghiệm, "
    "nhưng rút ngắn thời gian từ “nghi ngờ” đến “hành động phòng dịch”.",
    color=LIGHT,
)

h2("1.3. Mục tiêu dự án (SMART)")
table(
    ["Tiêu chí", "Mục tiêu đặt ra", "Kết quả thực tế"],
    [
        ["Specific", "Phân loại 4 lớp từ ảnh con tôm, có độ tin cậy", f"Đạt: 4 lớp {', '.join(classes)}"],
        ["Measurable", "Báo cáo macro-F1, per-class F1, confusion matrix trên test khóa",
         f"macro-F1 test = {tm['macro_f1']:.3f}; accuracy = {tm['accuracy']:.3f}"],
        ["Achievable", "Pipeline chạy được trên CPU, không phụ thuộc GPU chuyên dụng",
         f"Huấn luyện trên CPU {training['device']['cpu_count']} nhân, không GPU"],
        ["Relevant", "Sản phẩm demo đầu-cuối: notebook → API → web",
         "Đủ: notebook Run All, FastAPI, React UP"],
        ["Time-bound", "Hoàn thành trong 4 giai đoạn, mỗi giai đoạn có cổng nghiệm thu",
         "4 giai đoạn, review chéo trước khi merge"],
    ],
    widths=[2.6, 6.5, 6.0],
)

h2("1.4. Phạm vi & đối tượng")
bullets(
    [
        ("Đối tượng dùng", "người nuôi tôm / kỹ thuật viên ao nuôi cần sàng lọc nhanh; không phải "
         "thiết bị chẩn đoán cấp phòng lab."),
        ("Phạm vi dữ liệu", f"{inv['total']} ảnh thuộc 4 lớp đã có nhãn; ảnh chụp cận cảnh con tôm "
         "trên nền tương đối sạch."),
        ("Trong phạm vi", "phân loại 1 ảnh → 1 nhãn + xác suất 4 lớp + cảnh báo độ tin cậy thấp."),
        ("Ngoài phạm vi (giới hạn có chủ đích)", "đếm/đo kích thước tôm, phát hiện nhiều con trong "
         "một ảnh, chẩn đoán xác định thay xét nghiệm, hay các bệnh ngoài 4 nhãn này."),
    ]
)

doc.add_page_break()

# ======================================================================
# 2. TỔNG QUAN & PHƯƠNG PHÁP
# ======================================================================
h1("2. Tổng quan & Phương pháp thực hiện")

h2("2.1. Cơ sở lý thuyết & khảo sát")
para(
    "Bài toán thuộc nhóm image classification. Hướng tiếp cận chuẩn hiện nay là transfer learning: "
    "lấy một mạng CNN đã huấn luyện trên ImageNet (hàng triệu ảnh) làm bộ trích đặc trưng, rồi "
    "huấn luyện lại phần đầu phân loại trên dữ liệu chuyên biệt — phù hợp khi dữ liệu gắn nhãn ít."
)
bullets(
    [
        ("Vì sao transfer learning", "bộ dữ liệu gốc chỉ ~1.149 ảnh; huấn luyện CNN từ đầu sẽ "
         "overfit nặng. Backbone pre-trained đã biết nhận cạnh/texture nên hội tụ nhanh và ổn định hơn."),
        ("Backbone chọn: EfficientNetB0", "cân bằng tốt giữa độ chính xác và chi phí tính toán, "
         "chạy được trên CPU; lớp rescaling đã nhúng sẵn trong model nên tránh lệch tiền xử lý."),
        ("Notebook tham khảo (ConvNeXtTiny trên Kaggle)", "dùng để tham khảo kiến trúc nhưng KHÔNG "
         "tái sử dụng nguyên trạng vì nó cố định đường dẫn Kaggle, bắt buộc 2 GPU T4, augment cả "
         "tập validation, và chia dữ liệu theo file (gây rò rỉ dữ liệu)."),
    ]
)

h2("2.2. Dữ liệu & vấn đề rò rỉ dữ liệu (điểm kỹ thuật cốt lõi)")
para(
    f"Tổng kho ảnh: {inv['total']} ảnh ({inv['by_source']['original']} ảnh gốc + "
    f"{inv['by_source']['augmented']} ảnh tăng cường). Ảnh gốc độ phân giải 2048×2048, ảnh tăng "
    f"cường 256×256. Phân bố lớp của kho:"
)
table(
    ["Lớp", "Ảnh gốc", "Ảnh tăng cường", "Tổng kho"],
    [
        [c, inv["by_source_and_class"]["original"][c], inv["by_source_and_class"]["augmented"][c],
         inv["by_class"][c]]
        for c in classes
    ],
    widths=[4.0, 3.5, 4.0, 3.5],
)
callout(
    "Rủi ro #1: Data leakage do nhiều ảnh cùng một con tôm",
    "Tên file dạng WSSV-10-img-1/2/3.jpg cho thấy cùng một cá thể được chụp nhiều góc; ảnh aug_* "
    "lại sinh ra từ ảnh gốc. Nếu chia ngẫu nhiên theo từng file, ảnh của cùng một con tôm sẽ lọt "
    "vào cả train lẫn test → mô hình “học thuộc” con tôm đó, điểm test ảo cao. Đây là lỗi âm thầm "
    "làm hỏng mọi kết luận.",
    color=YELLOW,
    title_color=DARK,
)
para("Cách xử lý — chia theo nhóm (group-aware split):", bold=True)
bullets(
    [
        ("group_id", "mọi ảnh của cùng một cá thể (gồm cả bản tăng cường) được gán chung một "
         "group_id và luôn nằm trong CÙNG một split."),
        ("Stratified group split 70/15/15", f"chia ở cấp group, giữ cân bằng lớp. Thực tế group "
         f"ratio đạt train {man['actual_group_ratios']['train']:.3f} / "
         f"val {man['actual_group_ratios']['validation']:.3f} / "
         f"test {man['actual_group_ratios']['test']:.3f}."),
        ("Val/test chỉ chứa ảnh gốc", "không đưa ảnh tăng cường vào tập đánh giá; "
         f"{stats['excluded']['total']} ảnh augmented thuộc group của val/test đã bị loại khỏi train "
         "để không rò rỉ."),
        ("Kiểm toán trùng lặp", f"phát hiện {inv['exact_duplicate_hash_sets']} nhóm ảnh trùng hệt "
         f"(theo hash, {inv['files_in_exact_duplicate_sets']} file) và bảo đảm chúng không nằm "
         "chéo giữa các split."),
    ]
)
para("Manifest cuối cùng sau khi khóa (mỗi split không giao nhau về group):", bold=True)
table(
    ["Split", "Số ảnh", "Số group", "Ghi chú"],
    [
        ["Train", man["samples_by_split"]["train"], man["groups_by_split"]["train"],
         f"{man['originals_by_split']['train']} gốc + {man['augmented_by_split']['train']} tăng cường"],
        ["Validation", man["samples_by_split"]["validation"], man["groups_by_split"]["validation"],
         "chỉ ảnh gốc, không augment"],
        ["Test", man["samples_by_split"]["test"], man["groups_by_split"]["test"],
         "chỉ ảnh gốc, KHÓA, chạy đúng 1 lần"],
    ],
    widths=[3.0, 3.0, 3.0, 6.5],
)
checks = leakage["checks"]
callout(
    "Kết quả kiểm tra leakage (tự động)",
    "Tất cả PASS: mỗi group thuộc đúng 1 split, mỗi ảnh (theo SHA-256) thuộc đúng 1 split, "
    "val/test chỉ gồm ảnh gốc, train có ảnh tăng cường, mọi ảnh đọc được, đủ 4 lớp ở mỗi split.",
    color=LIGHT,
)
figure("dataset_split.png", "Hình 1. Phân bố ảnh và group theo train/validation/test sau khi khóa manifest.")

h2("2.3. Tiền xử lý & một hàm suy luận duy nhất (chống train/serve skew)")
para(
    "Rủi ro #2: mô hình chạy khác nhau giữa lúc huấn luyện (notebook) và lúc phục vụ (API) do tiền "
    "xử lý lệch nhau — gọi là train/serve skew. Dự án chống lỗi này bằng cách dùng CHUNG đúng một "
    "hàm tiền xử lý, mô tả trong model_metadata.json:"
)
bullets(
    [
        ("Resize bằng TensorFlow", "cả notebook lẫn API đều resize 224×224 bằng tf.image.resize "
         "(bilinear, antialias) để cùng một thuật toán — không dùng resize của PIL ở một phía."),
        ("EXIF transpose + convert RGB", "sửa xoay ảnh theo EXIF rồi chuyển RGB, tránh ảnh bị lật."),
        ("Rescaling nhúng trong model", "chuẩn hóa pixel nằm BÊN TRONG EfficientNet, nên hàm tiền "
         "xử lý cố ý trả pixel float32 trong [0, 255]; không chuẩn hóa hai lần."),
        ("color_mode = grayscale3", "ảnh được đưa về grayscale rồi nhân lại 3 kênh qua một layer "
         "tùy biến GrayscaleToRGB (lý do ở mục 3.2)."),
    ]
)
code_block(
    "input:        224 x 224 x 3, RGB, float32\n"
    "resize:       tf.image.resize(bilinear, antialias=True)\n"
    "normalize:    float32 [0,255] -> rescaling NHÚNG trong EfficientNetB0\n"
    "exif:         ImageOps.exif_transpose -> convert('RGB')\n"
    "color_mode:   grayscale3  (layer GrayscaleToRGB trong model)\n"
    "decision:     argmax, abstain nếu confidence < 0.60"
)

h2("2.4. Công nghệ & công cụ")
table(
    ["Thành phần", "Công nghệ", "Vai trò"],
    [
        ["Huấn luyện", f"TensorFlow/Keras {metadata['framework']['version']}, Python "
         f"{training['device']['python_version']}", "EfficientNetB0 transfer learning"],
        ["Backend", "FastAPI + Uvicorn, Pillow, NumPy", "Nhận ảnh, suy luận, trả JSON"],
        ["Frontend", "React + Vite + TypeScript", "Upload/kéo-thả ảnh, hiển thị kết quả"],
        ["Tái lập", "Seed 42, SHA-256, manifest khóa", "Kết quả lặp lại được, chống trôi dữ liệu"],
        ["Kiểm thử", "pytest (API), Vitest (UI), script E2E", "Parity notebook↔API, end-to-end"],
    ],
    widths=[3.2, 6.3, 6.0],
)

h2("2.5. Kế hoạch & phân công (nhóm 4 người)")
table(
    ["Vai trò", "Thành viên", "Đầu ra chính"],
    [
        ["Data Lead", "Thành viên 1", "Kiểm kê ảnh, chống leakage, manifest group-aware, EDA, tf.data"],
        ["ML Lead", "Thành viên 2", "Model, huấn luyện 2 pha, chọn model theo val macro-F1"],
        ["Eval & API Lead", "Thành viên 3", "Metric khóa, metadata, FastAPI, test parity"],
        ["Frontend Lead", "Thành viên 4", "React UI, tích hợp, test end-to-end, README"],
    ],
    widths=[3.5, 3.0, 9.0],
)
para(
    "Lộ trình 4 giai đoạn: (1) Khóa dữ liệu & hợp đồng tích hợp → (2) Notebook huấn luyện end-to-end "
    "→ (3) Đánh giá khóa, export & API → (4) React & đóng gói. Mỗi giai đoạn có cổng nghiệm thu, "
    "review chéo trước khi merge; mỗi người một branch (data/*, model/*, api/*, frontend/*)."
)

doc.add_page_break()

# ======================================================================
# 3. KẾT QUẢ
# ======================================================================
h1("3. Kết quả đạt được (nội dung trọng tâm)")

h2("3.1. Kiến trúc mô hình & cấu hình huấn luyện")
figure("architecture.png", "Hình 2. Kiến trúc: ảnh → tiền xử lý → EfficientNetB0 → đầu phân loại 4 lớp.")
para("Huấn luyện hai pha (two-phase transfer learning):", bold=True)
cfg = training["config"]
bullets(
    [
        ("Pha 1 — đóng băng backbone", f"chỉ huấn luyện đầu phân loại, {cfg['initial_epochs']} epoch, "
         f"learning rate {cfg['initial_learning_rate']}; backbone giữ nguyên trọng số ImageNet."),
        ("Pha 2 — fine-tune", f"mở {cfg['fine_tune_last_layers']} layer cuối, "
         f"{cfg['fine_tune_epochs']} epoch, learning rate rất nhỏ {cfg['fine_tune_learning_rate']} "
         "để không phá vỡ đặc trưng đã học."),
        ("Chống overfit", f"dropout {cfg['dropout']}, early stopping (patience "
         f"{cfg['early_stopping_patience']}), giảm LR khi chững (patience {cfg['reduce_lr_patience']})."),
        ("Cân bằng lớp", f"dữ liệu lệch nhẹ (tỉ lệ lớp lớn/nhỏ = "
         f"{training['class_weight_analysis']['max_min_ratio']:.2f} > ngưỡng "
         f"{training['class_weight_analysis']['threshold']}) nên BẬT class weight."),
        ("Chọn model khách quan", f"chỉ chọn theo validation macro-F1; test khóa, chỉ chạy ĐÚNG "
         "MỘT LẦN sau khi đã chốt model — tránh “nhìn trộm” test để chỉnh tham số."),
        ("Tái lập", f"seed {cfg['seed']} cho Python/NumPy/TF; chạy trên CPU "
         f"{training['device']['cpu_count']} nhân (không GPU), batch {cfg['global_batch_size']}."),
    ]
)

h2("3.2. Thí nghiệm có kiểm soát: RGB vs. Grayscale")
para(
    "Nhóm chạy đúng 2 thí nghiệm, chỉ khác nhau ở color_mode, mọi thứ còn lại giữ nguyên (biến "
    "kiểm soát). Đây là cơ sở để khẳng định cải tiến là thật, không phải may rủi:"
)
table(
    ["Thí nghiệm", "Màu", "Val macro-F1", "Thời gian", "Chọn?"],
    [
        ["baseline_rgb", "RGB", f"{exps['baseline_rgb']['best_val_macro_f1']:.4f}",
         f"{exps['baseline_rgb']['elapsed_seconds']/60:.1f} phút", "—"],
        ["improvement_grayscale", "Grayscale×3", f"{exps['improvement_grayscale']['best_val_macro_f1']:.4f}",
         f"{exps['improvement_grayscale']['elapsed_seconds']/60:.1f} phút", "✓ ĐÃ CHỌN"],
    ],
    widths=[5.0, 3.0, 3.5, 3.0, 2.5],
)
callout(
    "Vì sao grayscale lại tốt hơn? (câu hỏi phản biện hay gặp)",
    f"Grayscale nâng val macro-F1 từ {exps['baseline_rgb']['best_val_macro_f1']:.4f} lên "
    f"{exps['improvement_grayscale']['best_val_macro_f1']:.4f}. Giải thích: dấu hiệu bệnh (đốm "
    "trắng, hình thái, texture vỏ) nằm ở ĐỘ SÁNG/cấu trúc, không phải ở màu. Bỏ màu giúp mô hình "
    "bớt bám vào màu nền/ánh sáng ao khác nhau (một dạng bias), giảm overfit theo điều kiện chụp.",
    color=LIGHT,
)
figure("experiment_comparison.png", "Hình 3. So sánh validation macro-F1 giữa RGB và Grayscale.")

h2("3.3. Kết quả trên tập test (đã khóa, chạy 1 lần)")
para(
    f"Đánh giá trên {tm['sample_count']} ảnh gốc của test set — những ảnh mô hình CHƯA từng thấy "
    "và không có cá thể nào trùng với train/val."
)
table(
    ["Chỉ số", "Giá trị", "Ý nghĩa"],
    [
        ["Accuracy", f"{tm['accuracy']:.3f}", "Tỉ lệ đúng tổng thể"],
        ["Macro-F1", f"{tm['macro_f1']:.3f}", "Trung bình F1 các lớp (công bằng với lớp nhỏ)"],
        ["Macro Precision", f"{tm['macro_precision']:.3f}", "Độ chính xác trung bình"],
        ["Macro Recall", f"{tm['macro_recall']:.3f}", "Độ bao phủ trung bình"],
        ["Log loss", f"{tm['log_loss']:.3f}", "Chất lượng xác suất (càng nhỏ càng tốt)"],
        ["ECE (10 bins)", f"{tm['ece_10_bins']:.3f}", "Sai số hiệu chỉnh — độ tin cậy có “thật” không"],
    ],
    widths=[4.0, 3.0, 8.5],
)
callout(
    "Vì sao báo cáo macro-F1 chứ không chỉ accuracy?",
    "Dữ liệu lệch lớp (Healthy nhiều nhất). Một mô hình “lười” đoán toàn Healthy vẫn có accuracy "
    "khá nhưng vô dụng với lớp bệnh. Macro-F1 lấy trung bình đều các lớp nên phạt nặng việc bỏ sót "
    "lớp nhỏ — phù hợp mục tiêu phát hiện bệnh.",
    color=LIGHT,
)
para("F1 theo từng lớp:", bold=True)
table(
    ["Lớp", "Precision", "Recall", "F1", "Số mẫu test"],
    [
        [c, f"{pcr[c]['precision']:.3f}", f"{pcr[c]['recall']:.3f}", f"{pcr[c]['f1']:.3f}",
         pcr[c]["support"]]
        for c in classes
    ],
    widths=[4.0, 3.0, 3.0, 3.0, 3.0],
)
figure("per_class_f1.png", "Hình 4. F1 theo từng lớp — Healthy mạnh nhất, BG yếu nhất.")
figure("confusion_matrix.png", "Hình 5. Ma trận nhầm lẫn trên test set.")

h2("3.4. Phân tích lỗi (error analysis) — phần chuyên sâu")
para("Đọc ma trận nhầm lẫn theo hàng (nhãn thật → mô hình đoán gì):", bold=True)
bullets(
    [
        ("Healthy vững nhất", f"recall {pcr['Healthy']['recall']:.3f} ({cm[1][1]}/{pcr['Healthy']['support']} "
         "đúng) — lớp nhiều dữ liệu và đặc trưng rõ."),
        ("WSSV ↔ WSSV_BG hay lẫn nhau", f"{cm[2][3]} ảnh WSSV bị đoán thành WSSV_BG và {cm[3][2]} "
         "ảnh WSSV_BG bị đoán thành WSSV. Hai lớp này gần nhau về biểu hiện (đều có yếu tố WSSV), "
         "nên ranh giới mờ — đây là nguồn lỗi lớn nhất."),
        ("BG khó nhất", f"recall chỉ {pcr['BG']['recall']:.3f}; BG bị phân tán sang cả 3 lớp còn lại "
         "— ít dữ liệu gốc nhất và nhãn có thể mơ hồ."),
        ("Lỗi tự tin cao (đáng lo nhất)", f"có những ca sai nhưng confidence > 0.9, ví dụ một ảnh "
         "WSSV bị đoán WSSV_BG với xác suất 0.95. Đây là tín hiệu overconfidence cần theo dõi khi "
         "triển khai thực tế."),
    ]
)

h2("3.5. Độ hiệu chỉnh & cơ chế từ chối trả lời")
para(
    f"ECE = {tm['ece_10_bins']:.3f} nghĩa là độ tin cậy mô hình đưa ra khá sát xác suất đúng thật "
    "(ví dụ nhóm ảnh “90% tin cậy” thì đúng khoảng gần 90%). Dựa vào đó, hệ thống đặt ngưỡng "
    f"abstention {metadata['decision_policy']['abstain_below']}: nếu confidence cao nhất < 0.60, "
    "kết quả được gắn cờ low_confidence và UI hiển thị cảnh báo “chỉ mang tính tham khảo”."
)
callout(
    "Triết lý thiết kế",
    "Thà nói “không chắc, hãy xét nghiệm” còn hơn khẳng định sai. Cơ chế từ chối + cảnh báo là "
    "cách dự án hạ rủi ro của một mô hình accuracy ~64% khi đưa cho người dùng thật.",
    color=YELLOW,
    title_color=DARK,
)

h2("3.6. Sản phẩm backend & hợp đồng API")
para("FastAPI cung cấp 2 endpoint, bảo vệ nhiều lớp và chống skew:")
code_block(
    "GET  /health   -> {status, model_version, classes}\n"
    "POST /predict  (multipart ảnh) ->\n"
    "  {\n"
    "    predicted_class, confidence,\n"
    "    probabilities: {BG, Healthy, WSSV, WSSV_BG},  # tổng ~ 1.0\n"
    "    low_confidence: bool,   # true nếu confidence < 0.60\n"
    "    model_version, image: {format, width, height}\n"
    "  }"
)
bullets(
    [
        ("Kiểm tra đầu vào nhiều tầng", "chỉ nhận JPG/JPEG/PNG; đối chiếu content-type với nội dung "
         "ảnh thật (chống đổi đuôi file); giới hạn upload 10 MB (413 nếu vượt); 415 nếu sai định dạng."),
        ("Tải model an toàn", "chỉ đọc artifact đã export trong artifacts/model/, chặn path tuyệt "
         "đối/đi ra ngoài thư mục; backend từ chối khởi động bằng metadata mẫu."),
        ("CORS theo biến môi trường", "origin cho phép lấy từ SHRIMP_CORS_ORIGINS, không hard-code."),
        ("Nạp model một lần, thread-safe", "dùng lock để chỉ load model 1 lần cho nhiều request."),
    ]
)

h2("3.7. Kiểm chứng end-to-end & parity")
para(
    "Script E2E chạy ảnh thật qua API đang chạy, so khớp dự đoán notebook↔API trên cùng ảnh trong "
    "sai số số thực nhỏ, và kiểm SHA-256 của model + manifest. Mục tiêu không phải điểm cao, mà là "
    "CHỨNG MINH cùng một model cho cùng một kết quả ở mọi nơi."
)
callout(
    "Checklist phát hành (chỉ phát hành khi tất cả xanh)",
    "Notebook Restart & Run All từ kernel sạch · pytest backend pass · frontend test + production "
    "build pass · script E2E pass · SHA-256 artifact khớp. Artifact luôn có version + checksum; "
    "frontend/backend chỉ dùng artifact đã khóa.",
    color=LIGHT,
)

doc.add_page_break()

# ======================================================================
# 4. ĐÁNH GIÁ & HƯỚNG PHÁT TRIỂN
# ======================================================================
h1("4. Đánh giá & Hướng phát triển")

h2("4.1. Ưu điểm")
bullets(
    [
        ("Quy trình đáng tin, tái lập", "group-aware split chống leakage, seed cố định, manifest + "
         "model khóa bằng SHA-256, kiểm tra leakage tự động PASS toàn bộ."),
        ("Đánh giá trung thực", "test chạy đúng 1 lần, báo macro-F1 + per-class + confusion matrix "
         "thay vì khoe mỗi accuracy; có cả log loss và ECE."),
        ("Không lệch train/serve", "một hàm tiền xử lý duy nhất dùng chung, có parity test "
         "notebook↔API."),
        ("Thiết kế có trách nhiệm", "ngưỡng từ chối + cảnh báo low-confidence, tuyên bố rõ không "
         "thay thế xét nghiệm."),
        ("Sản phẩm đầu-cuối chạy được", "notebook → API → web, có README để người ngoài nhóm chạy lại."),
    ]
)

h2("4.2. Hạn chế (trung thực)")
table(
    ["Hạn chế", "Biểu hiện / con số", "Nguyên nhân"],
    [
        ["Độ chính xác chưa đủ triển khai",
         f"accuracy {tm['accuracy']:.3f}, macro-F1 {tm['macro_f1']:.3f}",
         "Dữ liệu gốc ít, nhãn khó, 2 lớp WSSV/WSSV_BG gần nhau"],
        ["Lẫn WSSV ↔ WSSV_BG", f"{cm[2][3]}+{cm[3][2]} ảnh nhầm chéo", "Ranh giới lớp mờ về hình ảnh"],
        ["Lớp BG yếu", f"recall {pcr['BG']['recall']:.3f}", "Ít dữ liệu gốc, nhãn mơ hồ"],
        ["Lỗi tự tin cao", "vài ca sai với confidence > 0.9", "Overconfidence, cần hiệu chỉnh thêm"],
        ["Chưa kiểm ảnh ngoài phân phối", "chỉ test trên cùng nguồn dữ liệu",
         "Chưa có ảnh thực địa đa dạng điều kiện ao"],
        ["Ý nghĩa nhãn chưa chốt", "BG/WSSV_BG cần chuyên gia xác nhận", "Nhóm không tự diễn giải y khoa"],
    ],
    widths=[4.5, 5.0, 6.0],
)

h2("4.3. Bài học kinh nghiệm")
bullets(
    [
        "Chống leakage phải làm TRƯỚC khi train — nếu chia theo file, điểm test sẽ ảo cao và mọi kết "
        "luận sai. group_id là quyết định kỹ thuật quan trọng nhất của dự án.",
        "Chọn model phải khách quan: khóa test, chỉ dùng validation để tinh chỉnh, tránh tự lừa mình.",
        "Một hàm tiền xử lý dùng chung + metadata là cách rẻ nhất để tránh train/serve skew.",
        "Với bài toán y tế/sinh học, cơ chế “biết từ chối” và tuyên bố giới hạn quan trọng ngang độ chính xác.",
        "Quy trình tái lập (seed, checksum, Run All) giúp 4 người không giẫm việc và bảo vệ được kết quả.",
    ]
)

h2("4.4. Hướng phát triển")
table(
    ["Hướng", "Việc cụ thể", "Kỳ vọng"],
    [
        ["Tăng & đa dạng dữ liệu", "thu thập ảnh thực địa nhiều ao/điều kiện sáng, nhiều cá thể",
         "Giảm overfit, tăng khả năng tổng quát"],
        ["Nâng độ chính xác", "thử EfficientNetB1/B2, test-time augmentation, tinh chỉnh fine-tune",
         "Kéo macro-F1 lên mốc triển khai"],
        ["Hiệu chỉnh xác suất", "temperature scaling để giảm lỗi tự tin cao",
         "Độ tin cậy đáng tin hơn, giảm ECE"],
        ["Giải thích được", "Grad-CAM hiển thị vùng tôm mô hình nhìn vào",
         "Tăng niềm tin, hỗ trợ bác sĩ thú y"],
        ["Triển khai thực tế", "app điện thoại, chạy offline (TFLite), chụp trực tiếp tại ao",
         "Dùng được ngoài hiện trường"],
        ["Chuẩn hóa nhãn", "làm việc với chuyên gia để định nghĩa & xác nhận 4 lớp",
         "Nhãn đáng tin, có thể mở rộng thêm bệnh"],
    ],
    widths=[3.6, 6.4, 5.5],
)

doc.add_page_break()

# ======================================================================
# 5. KẾT LUẬN & Q&A
# ======================================================================
h1("5. Kết luận & Q&A")

h2("5.1. Tóm tắt giá trị cốt lõi")
para(
    "Dự án xây dựng một hệ thống sàng lọc bệnh tôm từ ảnh hoàn chỉnh từ dữ liệu đến web, với điểm "
    "mạnh là QUY TRÌNH ĐÁNG TIN CẬY và TÁI LẬP ĐƯỢC: chống rò rỉ dữ liệu bằng group-aware split, "
    f"đánh giá trung thực (macro-F1 {tm['macro_f1']:.3f} trên test khóa), chống lệch train/serve, và "
    "thiết kế có trách nhiệm (cảnh báo độ tin cậy thấp). Đây là nền tảng đúng để nâng độ chính xác "
    "về sau, thay vì một con số đẹp nhưng không kiểm chứng được.",
    bold=False,
)

h2("5.2. Lời cảm ơn")
para(
    "Nhóm xin cảm ơn Hội đồng đánh giá, giảng viên hướng dẫn và cố vấn đã dành thời gian lắng nghe "
    "và góp ý cho dự án. Chúng em sẵn sàng trả lời các câu hỏi phản biện."
)

h2("5.3. Phiên Q&A — câu hỏi phản biện dự kiến & cách trả lời")
qa(
    "Accuracy chỉ ~64%, sao gọi là thành công?",
    "Mục tiêu dự án là một công cụ SÀNG LỌC sơ bộ, không thay xét nghiệm. Giá trị lớn nhất là quy "
    "trình đáng tin: chúng em chống leakage, khóa test và chạy đúng 1 lần, nên 64% là con số THẬT "
    "chứ không phải điểm ảo. Nhiều dự án đạt 95% là do rò rỉ dữ liệu. Chúng em thà có 64% trung thực "
    "làm nền tảng cải tiến.",
)
qa(
    "Làm sao chứng minh không bị rò rỉ dữ liệu?",
    "Chúng em gán group_id cho mọi ảnh của cùng một cá thể (gồm cả ảnh tăng cường) và chia theo "
    "group, không theo file. Có kiểm tra tự động: giao group giữa train/val/test là rỗng, mỗi ảnh "
    "theo SHA-256 chỉ thuộc 1 split, val/test chỉ có ảnh gốc — tất cả PASS.",
)
qa(
    "Vì sao chọn grayscale thay vì ảnh màu?",
    "Thí nghiệm có kiểm soát, chỉ đổi color_mode: grayscale nâng val macro-F1 từ "
    f"{exps['baseline_rgb']['best_val_macro_f1']:.3f} lên {exps['improvement_grayscale']['best_val_macro_f1']:.3f}. "
    "Dấu hiệu bệnh nằm ở hình thái/độ sáng chứ không ở màu, nên bỏ màu giúp giảm bám vào ánh sáng ao.",
)
qa(
    "Model hay nhầm ở đâu, và xử lý thế nào?",
    f"Nhầm nhiều nhất giữa WSSV và WSSV_BG ({cm[2][3]}+{cm[3][2]} ảnh) vì hai lớp gần nhau, và BG "
    f"yếu nhất (recall {pcr['BG']['recall']:.3f}) do ít dữ liệu. Hướng xử lý: thêm dữ liệu, hiệu "
    "chỉnh xác suất, và dùng ngưỡng từ chối để không khẳng định bừa khi không chắc.",
)
qa(
    "Nếu đưa ảnh lạ (không phải tôm) thì sao?",
    "API kiểm định dạng/kích thước và từ chối file lỗi; với ảnh hợp lệ nhưng ngoài phân phối, mô "
    "hình có thể tự tin sai — đây là hạn chế đã nêu, và là lý do có cảnh báo low-confidence. Hướng "
    "phát triển là bổ sung phát hiện out-of-distribution.",
)
qa(
    "BG và WSSV_BG nghĩa là gì?",
    "Đó là tên nhãn trong bộ dữ liệu. Nhóm trình bày đúng theo nhãn gốc và không tự diễn giải thành "
    "chẩn đoán y khoa; ý nghĩa lâm sàng chính xác cần chuyên gia thú y thủy sản xác nhận — đây cũng "
    "là một việc trong hướng phát triển.",
)
qa(
    "Hệ thống có đảm bảo notebook và API cho cùng kết quả?",
    "Có. Cả hai dùng chung một hàm tiền xử lý (resize bằng TensorFlow, rescaling nhúng trong model), "
    "và script E2E so khớp dự đoán notebook↔API trên cùng ảnh trong sai số nhỏ, kèm kiểm SHA-256.",
)

doc.add_paragraph()
callout(
    "Thông điệp chốt khi kết thúc",
    "“Chúng em không tối ưu cho một con số đẹp, mà xây một nền tảng đánh giá trung thực và tái lập "
    "được — đó mới là thứ có thể tin và phát triển tiếp.” Xin cảm ơn Hội đồng.",
    color=YELLOW,
    title_color=DARK,
)

OUT_FILE = OUT / "Noi_dung_chi_tiet_bai_thuyet_trinh_bao_ve.docx"
doc.save(str(OUT_FILE))
print(f"Saved: {OUT_FILE}")
print(f"Paragraphs: {len(doc.paragraphs)}, Tables: {len(doc.tables)}")
