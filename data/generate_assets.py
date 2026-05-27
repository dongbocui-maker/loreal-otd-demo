"""Generate mock PDF contract and bank transfer screenshot for the demo."""

import sys
import os

# ---------------------------------------------------------------------------
# Mock Contract PDF (reportlab)
# ---------------------------------------------------------------------------

def generate_contract_pdf(output_path):
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
    from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        topMargin=2*cm, bottomMargin=2*cm,
        leftMargin=2.5*cm, rightMargin=2.5*cm,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "Title", parent=styles["Heading1"],
        fontSize=16, alignment=TA_CENTER, spaceAfter=6,
    )
    subtitle_style = ParagraphStyle(
        "Subtitle", parent=styles["Normal"],
        fontSize=11, alignment=TA_CENTER, spaceAfter=20, textColor=colors.HexColor("#555555"),
    )
    section_style = ParagraphStyle(
        "Section", parent=styles["Heading2"],
        fontSize=12, spaceBefore=16, spaceAfter=6, textColor=colors.HexColor("#1A237E"),
    )
    body_style = ParagraphStyle(
        "Body", parent=styles["Normal"],
        fontSize=10, leading=16, spaceAfter=8,
    )
    highlight_style = ParagraphStyle(
        "Highlight", parent=styles["Normal"],
        fontSize=10, leading=16, spaceAfter=8,
        backColor=colors.HexColor("#FFF3E0"),
        borderColor=colors.HexColor("#FF8F00"),
        borderWidth=1, borderPadding=6,
    )

    story = []

    # Header
    story.append(Paragraph("销售合作框架协议", title_style))
    story.append(Paragraph("Framework Sales Cooperation Agreement", subtitle_style))
    story.append(HRFlowable(width="100%", thickness=2, color=colors.HexColor("#1A237E")))
    story.append(Spacer(1, 0.4*cm))

    # Basic info table
    info_data = [
        ["合同编号", "WX-2026-FY-0023", "版本", "更新版 (Rev.2)"],
        ["签署日期", "2026年5月15日", "生效日期", "2026年6月1日"],
        ["甲方（供应商）", "欧莱雅（中国）有限公司", "乙方（客户）", "Watson's China Ltd."],
        ["合同期限", "2026年6月1日 — 2027年5月31日", "适用渠道", "KA 连锁药妆 / 综合零售"],
    ]
    info_table = Table(info_data, colWidths=[3.5*cm, 5.5*cm, 2.5*cm, 5*cm])
    info_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#E8EAF6")),
        ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#E8EAF6")),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CCCCCC")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(info_table)
    story.append(Spacer(1, 0.5*cm))

    # Section 1
    story.append(Paragraph("第一条 — 合作范围与商品品类", section_style))
    story.append(Paragraph(
        "本协议适用于欧莱雅集团旗下以下品牌在乙方渠道的销售合作："
        "兰蔻 (Lancôme)、赫莲娜 (HR)、科颜氏 (Kiehl's)、碧欧泉 (Biotherm)、"
        "薇姿 (Vichy)、理肤泉 (La Roche-Posay)，共计约 800+ SKU。",
        body_style,
    ))

    # Section 2 — Payment Terms (KEY: Net 45 — this is the conflict)
    story.append(Paragraph("第二条 — 付款条件", section_style))
    story.append(Paragraph(
        "⚠️  本协议更新条款：经双方协商，付款账期由原 Net 60 调整如下：",
        body_style,
    ))
    story.append(Paragraph(
        "<b>付款账期：Net 45（发票开具后45个自然日内付款）</b><br/>"
        "付款方式：银行转账，收款账户见附件一。<br/>"
        "逾期罚息：按逾期金额日利率 0.05% 计算。",
        highlight_style,
    ))
    story.append(Paragraph(
        "注：本条款仅适用于本协议框架内订单，不影响乙方其他现行协议条款。",
        body_style,
    ))

    # Section 3
    story.append(Paragraph("第三条 — 交货条件", section_style))
    story.append(Paragraph(
        "交货方式：DAP（目的地交货）上海仓储中心（地址：上海市浦东新区XX路XX号）。<br/>"
        "标准交货周期：订单确认后 3-5 个工作日。<br/>"
        "紧急订单：需提前 48 小时书面申请，加急费用由乙方承担。",
        body_style,
    ))

    # Section 4
    story.append(Paragraph("第四条 — 退货政策", section_style))
    story.append(Paragraph(
        "商品质量问题：收货后 30 日内，可申请退货，费用由甲方承担。<br/>"
        "非质量问题退货：需书面申请，经甲方审批，退货比例不超过当期采购额 5%。<br/>"
        "促销商品：不适用无理由退货政策。",
        body_style,
    ))

    # Section 5
    story.append(Paragraph("第五条 — 价格与折扣", section_style))
    story.append(Paragraph(
        "按照双方签署的年度价格协议（文件编号 WX-PRICE-2026）执行。<br/>"
        "年度返利：根据实际采购额，按季度结算，返利比例详见附件二。",
        body_style,
    ))

    # Signature block
    story.append(Spacer(1, 1*cm))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#CCCCCC")))
    story.append(Spacer(1, 0.3*cm))
    sig_data = [
        ["甲方代表签字", "", "乙方代表签字", ""],
        ["欧莱雅（中国）有限公司", "", "Watson's China Ltd.", ""],
        ["签署日期：___________", "", "签署日期：___________", ""],
    ]
    sig_table = Table(sig_data, colWidths=[6*cm, 2*cm, 6*cm, 2*cm])
    sig_table.setStyle(TableStyle([
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(sig_table)

    doc.build(story)
    print(f"Contract PDF generated: {output_path}")


# ---------------------------------------------------------------------------
# Mock Bank Transfer Screenshot (Pillow)
# ---------------------------------------------------------------------------

def generate_transfer_screenshot(output_path):
    from PIL import Image, ImageDraw, ImageFont
    import textwrap

    W, H = 750, 1200
    img = Image.new("RGB", (W, H), color="#F5F5F5")
    draw = ImageDraw.Draw(img)

    # Try to use system font; fall back to default
    try:
        font_large = ImageFont.truetype("/System/Library/Fonts/PingFang.ttc", 32)
        font_med = ImageFont.truetype("/System/Library/Fonts/PingFang.ttc", 24)
        font_small = ImageFont.truetype("/System/Library/Fonts/PingFang.ttc", 20)
        font_tiny = ImageFont.truetype("/System/Library/Fonts/PingFang.ttc", 17)
    except Exception:
        font_large = ImageFont.load_default()
        font_med = font_large
        font_small = font_large
        font_tiny = font_large

    # Phone status bar
    draw.rectangle([0, 0, W, 44], fill="#1A237E")
    draw.text((20, 12), "09:24", fill="white", font=font_small)
    draw.text((620, 12), "100%  WiFi", fill="white", font=font_small)

    # App header
    draw.rectangle([0, 44, W, 110], fill="#E53935")
    draw.text((W//2 - 80, 68), "招商银行", fill="white", font=font_large)

    # Card background
    draw.rectangle([30, 130, W-30, 520], fill="white", outline="#E0E0E0", width=1)

    # Title
    draw.text((W//2 - 120, 150), "转账汇款回单", fill="#212121", font=font_large)
    draw.line([50, 200, W-50, 200], fill="#E0E0E0", width=1)

    # Status badge
    draw.rounded_rectangle([W//2 - 80, 215, W//2 + 80, 255], radius=20, fill="#E8F5E9")
    draw.text((W//2 - 60, 225), "✓  转账成功", fill="#2E7D32", font=font_small)

    # Amount
    draw.text((W//2 - 20, 275), "¥", fill="#212121", font=font_med)
    draw.text((W//2 - 10, 260), "1,500,000.00", fill="#212121", font=font_large)

    draw.line([50, 320, W-50, 320], fill="#F0F0F0", width=1)

    # Details
    rows = [
        ("付款账户", "招商银行  6214 **** **** 8823"),
        ("付款方", "屈臣氏 (深圳) 有限公司"),
        ("收款账户", "招商银行  0703 **** **** 6671"),
        ("收款方", "欧莱雅（中国）有限公司"),
        ("转账时间", "2026-05-27  09:24:38"),
        ("流水号", "CMB20260527092438001"),
        ("用途备注", "货款 SO-2026-0891"),
    ]

    y = 340
    for label, value in rows:
        draw.text((55, y), label, fill="#757575", font=font_tiny)
        draw.text((55, y + 22), value, fill="#212121", font=font_small)
        y += 62
        draw.line([50, y - 8, W-50, y - 8], fill="#F5F5F5", width=1)

    # Footer
    draw.rectangle([30, 540, W-30, 600], fill="#E3F2FD", outline="#90CAF9", width=1)
    draw.text((50, 555), "温馨提示：银行清算需 2-4 小时，如有疑问请联系客服 95555", fill="#1565C0", font=font_tiny)

    # Stamp / watermark
    draw.ellipse([W-160, 460, W-50, 560], outline="#E53935", width=3)
    draw.text((W-140, 490), "已处理", fill="#E53935", font=font_med)

    img.save(output_path, "PNG", dpi=(150, 150))
    print(f"Transfer screenshot generated: {output_path}")


if __name__ == "__main__":
    base = os.path.dirname(__file__)
    generate_contract_pdf(os.path.join(base, "mock_contract.pdf"))
    generate_transfer_screenshot(os.path.join(base, "mock_screenshot.png"))
    print("All assets generated.")
