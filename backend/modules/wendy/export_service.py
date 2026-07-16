"""通告导出服务 — Word + PDF"""

import io
import os
from datetime import datetime
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from modules.wendy.models import Notice

# Word 导出
def export_notice_word(notice: Notice) -> io.BytesIO:
    """导出通告为 Word .docx"""
    from docx import Document
    from docx.shared import Pt, Cm
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    doc = Document()

    # 标题
    title_p = doc.add_heading(notice.title or "通告", level=1)
    title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # 正文
    for line in (notice.content_zh or "").split("\n"):
        p = doc.add_paragraph(line.strip())
        p.paragraph_format.line_spacing = 1.5

    # 落款
    doc.add_paragraph("")
    doc.add_paragraph(f"培英中學校務處")
    doc.add_paragraph(f"{datetime.now().strftime('%Y年%m月%d日')}")

    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)
    return buf


# PDF 导出
def export_notice_pdf(notice: Notice) -> io.BytesIO:
    """导出通告为 PDF"""
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    # 尝试注册中文字体（Windows 系统字体）
    font_paths = [
        "C:/Windows/Fonts/msyh.ttc",       # 微软雅黑
        "C:/Windows/Fonts/simsun.ttc",      # 宋体
        "C:/Windows/Fonts/mingliu.ttc",     # 细明体
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
    ]
    font_name = "Helvetica"
    for fp in font_paths:
        if os.path.exists(fp):
            try:
                pdfmetrics.registerFont(TTFont("CJKFont", fp))
                font_name = "CJKFont"
                break
            except Exception:
                continue

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4,
                            topMargin=2*cm, bottomMargin=2*cm,
                            leftMargin=2.5*cm, rightMargin=2.5*cm)

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("TitleCN", parent=styles["Title"],
                                 fontName=font_name, fontSize=16, spaceAfter=20,
                                 alignment=1)  # 居中
    body_style = ParagraphStyle("BodyCN", parent=styles["Normal"],
                                fontName=font_name, fontSize=12, spaceAfter=6,
                                leading=18)

    elements = []
    elements.append(Paragraph(notice.title or "通告", title_style))
    elements.append(Spacer(1, 12))

    for line in (notice.content_zh or "").split("\n"):
        line = line.strip()
        if not line:
            elements.append(Spacer(1, 6))
        else:
            elements.append(Paragraph(line.replace("\n", "<br/>"), body_style))

    elements.append(Spacer(1, 24))
    elements.append(Paragraph("培英中學校務處", body_style))
    elements.append(Paragraph(datetime.now().strftime("%Y年%m月%d日"), body_style))

    doc.build(elements)
    buf.seek(0)
    return buf


# 月历 Excel 导出
MONTH_NAMES_CN = ["","一月","二月","三月","四月","五月","六月","七月","八月","九月","十月","十一月","十二月"]
DAY_NAMES_CN = ["一","二","三","四","五","六","日"]

def export_calendar_excel(calendar_data: dict) -> io.BytesIO:
    """导出月历为 Excel (.xlsx)"""
    from openpyxl import Workbook
    from openpyxl.styles import Font, Alignment, PatternFill, Border, Side

    wb = Workbook()
    ws = wb.active
    y, m = calendar_data["year"], calendar_data["month"]
    ws.title = f"{y}年{MONTH_NAMES_CN[m]}"

    # 标题行
    ws.merge_cells("A1:G1")
    ws["A1"] = f"{y}年 {MONTH_NAMES_CN[m]} 公假及代課月曆"
    ws["A1"].font = Font(size=14, bold=True)
    ws["A1"].alignment = Alignment(horizontal="center")

    # 星期头
    header_font = Font(bold=True, size=10)
    header_fill = PatternFill(start_color="F8FAFC", end_color="F8FAFC", fill_type="solid")
    thin_border = Border(
        left=Side(style="thin"), right=Side(style="thin"),
        top=Side(style="thin"), bottom=Side(style="thin"),
    )
    for i, d in enumerate(DAY_NAMES_CN, 1):
        cell = ws.cell(row=2, column=i, value=d)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")
        cell.border = thin_border

    # 构建日期网格
    days = calendar_data["days"]
    from datetime import date
    first_dow = date(y, m, 1).weekday()  # 0=Mon
    row = 3
    col = first_dow + 1  # 1-indexed

    for day in days:
        events = []
        for l in day.get("leaves", []):
            events.append(f"● {l['teacher_name']} {l['type']}")
        for s in day.get("substitutes", []):
            events.append(f"● {s['absent_teacher_name']}→{s['substitute_teacher_name']} 第{s['period']}节")

        cell_value = str(day["day"])
        if events:
            cell_value += "\n" + "\n".join(events[:3])

        cell = ws.cell(row=row, column=col, value=cell_value)
        cell.alignment = Alignment(wrap_text=True, vertical="top")
        cell.border = thin_border
        if day.get("is_today"):
            cell.fill = PatternFill(start_color="F0F9FF", end_color="F0F9FF", fill_type="solid")

        col += 1
        if col > 7:
            col = 1
            row += 1

    # 设置列宽行高
    for c in range(1, 8):
        ws.column_dimensions[chr(64 + c)].width = 16
    for r in range(3, row + 2):
        ws.row_dimensions[r].height = 60

    # 统计
    stats = calendar_data.get("statistics", {})
    stat_row = row + 2
    ws.cell(row=stat_row, column=1, value="統計").font = Font(bold=True, size=12)
    ws.cell(row=stat_row + 1, column=1, value=f"公假 {stats.get('leave_days',{}).get('公假',0)} 天")
    ws.cell(row=stat_row + 2, column=1, value=f"病假 {stats.get('leave_days',{}).get('病假',0)} 天")
    ws.cell(row=stat_row + 3, column=1, value=f"代課 {stats.get('sub_count',0)} 節")
    ws.cell(row=stat_row + 4, column=1, value=f"請假教師 {stats.get('absent_teachers',0)} 人")

    if stats.get("sub_ranking"):
        rank_row = stat_row + 6
        ws.cell(row=rank_row, column=1, value="代課教師排行").font = Font(bold=True, size=12)
        for i, r in enumerate(stats["sub_ranking"][:5]):
            ws.cell(row=rank_row + 1 + i, column=1, value=f"{r['teacher_name']}：{r['count']} 節")

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf
