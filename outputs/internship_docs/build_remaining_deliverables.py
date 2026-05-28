from __future__ import annotations

import html
import textwrap
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


OUT = Path(__file__).resolve().parent
REPORT_PDF = OUT / "NeuralRetail_Internship_Progress_Report_4.pdf"
PPTX_PATH = OUT / "NeuralRetail_Review_4_Remaining_Work.pptx"
PPT_PDF = OUT / "NeuralRetail_Review_4_Remaining_Work.pdf"

STUDENT = "Mansi Arun Patil"
ROLL = "BT42030"
COURSE = "Final Year B.Tech CSE"
YEAR = "2025-26"

WEEKS = [
    (
        "5",
        "30 March",
        "4 April",
        "Implemented the reusable data pipeline for NeuralRetail. Raw churn and time-series data were loaded, cleaned, validated, and saved in the processed layer. Reusable helpers were completed for duplicate removal, missing value handling, text trimming, date conversion, and safe CSV loading. Feature engineering was expanded with time features and lag features.",
    ),
    (
        "6",
        "6 April",
        "11 April",
        "Built the working machine learning layer. The demand forecasting module trained an ARIMA model and generated a 30-day forecast output. The churn prediction module trained an XGBoost pipeline with numeric and categorical preprocessing, ROC-AUC based evaluation, saved Joblib model artifacts, and generated churn prediction CSV output.",
    ),
    (
        "7",
        "13 April",
        "18 April",
        "Developed the backend serving layer using FastAPI. Added health, demand forecast, and churn prediction endpoints. Integrated saved model loading, Pydantic request/response schemas, fallback forecast handling, SQLAlchemy database setup, and persistence models for forecast and churn prediction records.",
    ),
    (
        "8",
        "20 April",
        "25 April",
        "Completed the user-facing dashboard and deployment foundation. A Streamlit dashboard was created for trend intelligence, forecast studio, and churn prediction. Dockerfile and docker-compose services were prepared for API, dashboard, PostgreSQL, and Redis. A smoke test was added for application readiness.",
    ),
]

PPT_SLIDES = [
    (
        "Internship Review - IV",
        [
            "Intern @ The Skybrisk",
            "B.Tech CSE",
            "Maharashtra Institute of Technology, Chh. Sambhajinagar",
            "Department of Computer Science and Engineering",
            STUDENT,
        ],
    ),
    (
        "Week 5 (30 March - 4 April)",
        [
            "Implemented reusable data ingestion and cleaning pipeline",
            "Saved cleaned churn and time-series files in processed layer",
            "Added time features: day, month, weekday, week of year",
            "Added lag features for forecasting preparation",
        ],
    ),
    (
        "Week 6 (6 April - 11 April)",
        [
            "Trained ARIMA demand forecasting model",
            "Generated 30-day forecast predictions",
            "Trained XGBoost churn prediction pipeline",
            "Saved model artifacts and prediction CSV files",
        ],
    ),
    (
        "Week 7 (13 April - 18 April)",
        [
            "Created FastAPI endpoints for health, demand, and churn",
            "Used Pydantic schemas for API request and response validation",
            "Connected model loading with cached serving logic",
            "Added SQLAlchemy database models for prediction storage",
        ],
    ),
    (
        "Week 8 (20 April - 25 April)",
        [
            "Completed Streamlit dashboard for NeuralRetail",
            "Added trend, forecast, and churn predictor pages",
            "Prepared Docker and docker-compose services",
            "Added API smoke test and final project documentation",
        ],
    ),
    (
        "Thank you!",
        [
            "Email: mansipatil71899@gmail.com",
            "LinkedIn: https://www.linkedin.com/in/mansi-patil-6343992b8",
            "GitHub: https://github.com/patil-08",
            "Looking forward to learning and growing together during this internship.",
        ],
    ),
]


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = [
        Path("C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf"),
        Path("C:/Windows/Fonts/calibrib.ttf" if bold else "C:/Windows/Fonts/calibri.ttf"),
    ]
    for candidate in candidates:
        if candidate.exists():
            return ImageFont.truetype(str(candidate), size)
    return ImageFont.load_default()


def draw_center(draw: ImageDraw.ImageDraw, xy: tuple[int, int], text: str, fnt, fill=(0, 0, 0)) -> None:
    x, y = xy
    bbox = draw.textbbox((0, 0), text, font=fnt)
    draw.text((x - (bbox[2] - bbox[0]) / 2, y), text, font=fnt, fill=fill)


def draw_wrapped(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int], text: str, fnt, fill=(0, 0, 0), line_gap=8) -> None:
    x1, y1, x2, _ = box
    max_width = x2 - x1
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        trial = f"{current} {word}".strip()
        width = draw.textbbox((0, 0), trial, font=fnt)[2]
        if width <= max_width or not current:
            current = trial
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    y = y1
    line_height = fnt.size + line_gap
    for line in lines:
        draw.text((x1, y), line, font=fnt, fill=fill)
        y += line_height


def draw_report_header(draw: ImageDraw.ImageDraw, page_no: int) -> None:
    draw.text((86, 40), "13", font=font(20), fill=(0, 0, 0))
    draw_center(draw, (620, 58), "G. S. Mandal's", font(25, True))
    draw_center(draw, (620, 93), "MAHARASHTRA INSTITUTE OF TECHNOLOGY", font(28, True))
    draw_center(draw, (620, 130), "(An Autonomous Institute)", font(22))
    draw_center(draw, (620, 165), 'Accredited with "Grade A" by NAAC', font(20))
    draw_center(
        draw,
        (620, 197),
        "Approved by All India Council for Technical Education (AICTE), New Delhi Permanently Affiliated to Dr.",
        font(16),
    )
    draw_center(draw, (620, 222), "Babasaheb Ambedkar Marathwada University, Aurangabad.", font(16))
    draw_center(draw, (620, 270), "Training, Placement and Entrepreneurship Cell", font(22, True))
    draw_center(draw, (620, 312), "Form No.3 (Internship Progress Report)", font(24, True))
    draw.line((90, 350, 1150, 350), fill=(0, 0, 0), width=2)
    draw.text((100, 372), f"Name of the student: {STUDENT}", font=font(18), fill=(0, 0, 0))
    draw.text((790, 372), f"Roll No. {ROLL}", font=font(18), fill=(0, 0, 0))
    draw.text((100, 410), f"Course: {COURSE}", font=font(18), fill=(0, 0, 0))
    draw.text((790, 410), f"Academic Year: {YEAR}", font=font(18), fill=(0, 0, 0))
    draw.text((1040, 40), f"Page {page_no}", font=font(14), fill=(70, 70, 70))


def build_report_pdf() -> None:
    pages: list[Image.Image] = []
    img = Image.new("RGB", (1240, 1754), "white")
    draw = ImageDraw.Draw(img)
    draw_report_header(draw, 1)

    x0, y0, w, h = 90, 470, 1060, 850
    cols = [x0, x0 + 92, x0 + 240, x0 + 388, x0 + w]
    rows = [y0, y0 + 86, y0 + 276, y0 + 466, y0 + 656, y0 + h]
    for x in cols:
        draw.line((x, y0, x, y0 + h), fill=(0, 0, 0), width=2)
    for y in rows:
        draw.line((x0, y, x0 + w, y), fill=(0, 0, 0), width=2)
    draw.text((x0 + 16, y0 + 12), "Week\nNo.", font=font(17, True), fill=(0, 0, 0), spacing=4)
    draw.text((x0 + 168, y0 + 14), "Date", font=font(17, True), fill=(0, 0, 0))
    draw.text((x0 + 118, y0 + 52), "From", font=font(15, True), fill=(0, 0, 0))
    draw.text((x0 + 276, y0 + 52), "To", font=font(15, True), fill=(0, 0, 0))
    draw.text((x0 + 440, y0 + 21), "Brief Weekly Report about the work done and or observations made", font=font(16, True), fill=(0, 0, 0))

    for idx, (week, start, end, desc) in enumerate(WEEKS):
        y = rows[idx + 1]
        draw.text((x0 + 35, y + 28), week, font=font(18), fill=(0, 0, 0))
        draw_wrapped(draw, (cols[1] + 12, y + 28, cols[2] - 12, rows[idx + 2] - 12), start, font(17))
        draw_wrapped(draw, (cols[2] + 12, y + 28, cols[3] - 12, rows[idx + 2] - 12), end, font(17))
        draw_wrapped(draw, (cols[3] + 18, y + 20, cols[4] - 18, rows[idx + 2] - 12), desc, font(16), line_gap=7)

    draw.text((95, 1362), "N.B.: Additional information, if any, may please be written on separate sheet.", font=font(16), fill=(0, 0, 0))
    draw_center(draw, (620, 1414), "ASSESSMENT/REMARK OF THE TRAINING OFFICER ON THE BASIS OF WORK", font(17, True))
    draw_center(draw, (620, 1442), "PERFORMED BY THE INTERN", font(17, True))
    ax, ay, aw, ah = 95, 1485, 1050, 110
    assessment_cols = [ax, ax + 175, ax + 350, ax + 525, ax + 700, ax + 875, ax + aw]
    for x in assessment_cols:
        draw.line((x, ay, x, ay + ah), fill=(0, 0, 0), width=2)
    draw.line((ax, ay, ax + aw, ay), fill=(0, 0, 0), width=2)
    draw.line((ax, ay + 52, ax + aw, ay + 52), fill=(0, 0, 0), width=2)
    draw.line((ax, ay + ah, ax + aw, ay + ah), fill=(0, 0, 0), width=2)
    labels = ["CRITERIA", "ATTENDANCE", "CONDUCT/\nDISCIPLINE", "PROGRESS", "MOTIVATION", "CO-\nOPERATION"]
    for i, label in enumerate(labels):
        draw_wrapped(draw, (assessment_cols[i] + 8, ay + 8, assessment_cols[i + 1] - 8, ay + 50), label, font(13, True))
    draw.text((ax + 18, ay + 68), "*GRADES", font=font(14), fill=(0, 0, 0))
    draw.text((95, 1625), "*GRADE ASSIGNED: A=EXCELLENT,B=GOOD,C=FAIR,D=AVERAGE,E=POOR", font=font(14), fill=(0, 0, 0))
    draw.text((110, 1690), "Signature of the student", font=font(15), fill=(0, 0, 0))
    draw.text((710, 1690), "Signature of the concerned officer with the seal of the organization", font=font(15), fill=(0, 0, 0))
    pages.append(img)
    pages[0].save(REPORT_PDF, "PDF", resolution=150.0)


def esc(text: str) -> str:
    return html.escape(text, quote=True)


def tx_box(idx: int, x: int, y: int, w: int, h: int, text: str, size: int, color: str = "111827", bold: bool = False) -> str:
    b = ' b="1"' if bold else ""
    return f"""
<p:sp><p:nvSpPr><p:cNvPr id="{idx}" name="Text {idx}"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr>
<p:spPr><a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{w}" cy="{h}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/><a:ln><a:noFill/></a:ln></p:spPr>
<p:txBody><a:bodyPr wrap="square"/><a:lstStyle/><a:p><a:r><a:rPr lang="en-US" sz="{size*100}"{b}><a:solidFill><a:srgbClr val="{color}"/></a:solidFill><a:latin typeface="Aptos"/></a:rPr><a:t>{esc(text)}</a:t></a:r></a:p></p:txBody></p:sp>"""


def rect(idx: int, x: int, y: int, w: int, h: int, fill: str) -> str:
    return f"""
<p:sp><p:nvSpPr><p:cNvPr id="{idx}" name="Rectangle {idx}"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>
<p:spPr><a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{w}" cy="{h}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:solidFill><a:srgbClr val="{fill}"/></a:solidFill><a:ln><a:noFill/></a:ln></p:spPr><p:txBody><a:bodyPr/><a:lstStyle/><a:p/></p:txBody></p:sp>"""


def slide_xml(title: str, bullets: list[str], slide_no: int) -> str:
    parts = [rect(2, 0, 0, 12192000, 6858000, "FFFFFF"), rect(3, 0, 0, 12192000, 360000, "D9EAD3")]
    parts.append(tx_box(4, 780000, 760000, 9000000, 760000, title, 34, "111827", True))
    if slide_no == 1:
        y = 1760000
        for i, line in enumerate(bullets, start=5):
            size = 23 if i < 9 else 26
            parts.append(tx_box(i, 900000, y, 9300000, 360000, line, size, "111827", i == 9))
            y += 520000
    elif slide_no == len(PPT_SLIDES):
        y = 1920000
        for i, line in enumerate(bullets, start=5):
            parts.append(tx_box(i, 980000, y, 9500000, 360000, line, 22, "111827", i == 5))
            y += 540000
    else:
        y = 1900000
        for i, line in enumerate(bullets, start=5):
            parts.append(tx_box(i, 1100000, y, 9600000, 420000, f"• {line}", 24, "111827"))
            y += 620000
    parts.append(rect(50, 0, 6420000, 12192000, 240000, "D9EAD3"))
    return f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sld xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"><p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>{''.join(parts)}</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>"""


def build_pptx() -> None:
    slides = [slide_xml(title, bullets, idx) for idx, (title, bullets) in enumerate(PPT_SLIDES, start=1)]
    overrides = "".join(
        f'<Override PartName="/ppt/slides/slide{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>'
        for i in range(1, len(slides) + 1)
    )
    sld_ids = "".join(f'<p:sldId id="{255+i}" r:id="rId{i}"/>' for i in range(1, len(slides) + 1))
    rels = "".join(
        f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide{i}.xml"/>'
        for i in range(1, len(slides) + 1)
    )
    slide_rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>
</Relationships>"""
    theme = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="Office Theme"><a:themeElements><a:clrScheme name="Office"><a:dk1><a:sysClr val="windowText" lastClr="000000"/></a:dk1><a:lt1><a:sysClr val="window" lastClr="FFFFFF"/></a:lt1><a:dk2><a:srgbClr val="1F2937"/></a:dk2><a:lt2><a:srgbClr val="F3F4F6"/></a:lt2><a:accent1><a:srgbClr val="70AD47"/></a:accent1><a:accent2><a:srgbClr val="5B9BD5"/></a:accent2><a:accent3><a:srgbClr val="FFC000"/></a:accent3><a:accent4><a:srgbClr val="ED7D31"/></a:accent4><a:accent5><a:srgbClr val="A5A5A5"/></a:accent5><a:accent6><a:srgbClr val="4472C4"/></a:accent6><a:hlink><a:srgbClr val="0563C1"/></a:hlink><a:folHlink><a:srgbClr val="954F72"/></a:folHlink></a:clrScheme><a:fontScheme name="Office"><a:majorFont><a:latin typeface="Aptos Display"/><a:ea typeface=""/><a:cs typeface=""/></a:majorFont><a:minorFont><a:latin typeface="Aptos"/><a:ea typeface=""/><a:cs typeface=""/></a:minorFont></a:fontScheme><a:fmtScheme name="Office"><a:fillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:gradFill rotWithShape="1"><a:gsLst><a:gs pos="0"><a:schemeClr val="phClr"/></a:gs><a:gs pos="100000"><a:schemeClr val="phClr"/></a:gs></a:gsLst><a:lin ang="5400000" scaled="0"/></a:gradFill><a:gradFill rotWithShape="1"><a:gsLst><a:gs pos="0"><a:schemeClr val="phClr"/></a:gs><a:gs pos="100000"><a:schemeClr val="phClr"/></a:gs></a:gsLst><a:lin ang="5400000" scaled="0"/></a:gradFill></a:fillStyleLst><a:lnStyleLst><a:ln w="9525"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln><a:ln w="25400"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln><a:ln w="38100"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln></a:lnStyleLst><a:effectStyleLst><a:effectStyle><a:effectLst/></a:effectStyle><a:effectStyle><a:effectLst/></a:effectStyle><a:effectStyle><a:effectLst/></a:effectStyle></a:effectStyleLst><a:bgFillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:bgFillStyleLst></a:fmtScheme></a:themeElements><a:objectDefaults/><a:extraClrSchemeLst/></a:theme>"""
    master = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sldMaster xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"><p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr></p:spTree></p:cSld><p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/><p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst><p:txStyles><p:titleStyle/><p:bodyStyle/><p:otherStyle/></p:txStyles></p:sldMaster>"""
    layout = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sldLayout xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" type="blank" preserve="1"><p:cSld name="Blank"><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr></p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sldLayout>"""
    app = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties" xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes"><Application>Microsoft PowerPoint</Application><PresentationFormat>Widescreen</PresentationFormat><Slides>6</Slides><Notes>0</Notes><HiddenSlides>0</HiddenSlides><MMClips>0</MMClips><ScaleCrop>false</ScaleCrop><HeadingPairs><vt:vector size="4" baseType="variant"><vt:variant><vt:lpstr>Theme</vt:lpstr></vt:variant><vt:variant><vt:i4>1</vt:i4></vt:variant><vt:variant><vt:lpstr>Slide Titles</vt:lpstr></vt:variant><vt:variant><vt:i4>6</vt:i4></vt:variant></vt:vector></HeadingPairs><TitlesOfParts><vt:vector size="7" baseType="lpstr"><vt:lpstr>Office Theme</vt:lpstr><vt:lpstr>Internship Review - IV</vt:lpstr><vt:lpstr>Week 5</vt:lpstr><vt:lpstr>Week 6</vt:lpstr><vt:lpstr>Week 7</vt:lpstr><vt:lpstr>Week 8</vt:lpstr><vt:lpstr>Thank you!</vt:lpstr></vt:vector></TitlesOfParts></Properties>"""
    core = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:dcmitype="http://purl.org/dc/dcmitype/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"><dc:title>NeuralRetail Review 4 Remaining Work</dc:title><dc:creator>Mansi Arun Patil</dc:creator><cp:lastModifiedBy>Mansi Arun Patil</cp:lastModifiedBy></cp:coreProperties>"""
    with zipfile.ZipFile(PPTX_PATH, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", f"""<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/><Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/><Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/><Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml"/><Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml"/><Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>{overrides}</Types>""")
        z.writestr("_rels/.rels", """<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="ppt/presentation.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/><Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/></Relationships>""")
        z.writestr("docProps/app.xml", app)
        z.writestr("docProps/core.xml", core)
        z.writestr("ppt/presentation.xml", f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?><p:presentation xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"><p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId{len(slides)+1}"/></p:sldMasterIdLst><p:sldIdLst>{sld_ids}</p:sldIdLst><p:sldSz cx="12192000" cy="6858000" type="wide"/><p:notesSz cx="6858000" cy="9144000"/><p:defaultTextStyle><a:defPPr><a:defRPr lang="en-US"/></a:defPPr></p:defaultTextStyle></p:presentation>""")
        z.writestr("ppt/_rels/presentation.xml.rels", f"""<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">{rels}<Relationship Id="rId{len(slides)+1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="slideMasters/slideMaster1.xml"/></Relationships>""")
        z.writestr("ppt/slideMasters/slideMaster1.xml", master)
        z.writestr("ppt/slideMasters/_rels/slideMaster1.xml.rels", """<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme" Target="../theme/theme1.xml"/></Relationships>""")
        z.writestr("ppt/slideLayouts/slideLayout1.xml", layout)
        z.writestr("ppt/slideLayouts/_rels/slideLayout1.xml.rels", """<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="../slideMasters/slideMaster1.xml"/></Relationships>""")
        z.writestr("ppt/theme/theme1.xml", theme)
        for i, slide in enumerate(slides, 1):
            z.writestr(f"ppt/slides/slide{i}.xml", slide)
            z.writestr(f"ppt/slides/_rels/slide{i}.xml.rels", slide_rels)


def build_presentation_pdf() -> None:
    pages: list[Image.Image] = []
    for idx, (title, bullets) in enumerate(PPT_SLIDES, start=1):
        img = Image.new("RGB", (1600, 900), "white")
        d = ImageDraw.Draw(img)
        d.rectangle((0, 0, 1600, 55), fill=(217, 234, 211))
        d.rectangle((0, 845, 1600, 900), fill=(217, 234, 211))
        d.text((105, 105), title, font=font(48, True), fill=(17, 24, 39))
        y = 245
        if idx == 1:
            for line in bullets:
                d.text((125, y), line, font=font(32, line == STUDENT), fill=(17, 24, 39))
                y += 70
        elif idx == len(PPT_SLIDES):
            for line in bullets:
                wrapped = textwrap.wrap(line, width=72)
                for j, row in enumerate(wrapped):
                    d.text((125, y), row, font=font(30, idx == len(PPT_SLIDES) and line == bullets[0]), fill=(17, 24, 39))
                    y += 50
                y += 18
        else:
            for line in bullets:
                d.text((145, y), u"\u2022", font=font(36), fill=(17, 24, 39))
                for row in textwrap.wrap(line, width=64):
                    d.text((190, y), row, font=font(34), fill=(17, 24, 39))
                    y += 58
                y += 28
        pages.append(img)
    pages[0].save(PPT_PDF, "PDF", resolution=150.0, save_all=True, append_images=pages[1:])


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    build_report_pdf()
    build_pptx()
    build_presentation_pdf()
    print(REPORT_PDF)
    print(PPTX_PATH)
    print(PPT_PDF)
