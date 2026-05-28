from __future__ import annotations

import html
import zipfile
from pathlib import Path
from textwrap import dedent


OUT = Path(__file__).resolve().parent
DOCX_PATH = OUT / "NeuralRetail_Remaining_Internship_Progress_Report.docx"
PPTX_PATH = OUT / "NeuralRetail_Remaining_Review_Presentation.pptx"


def esc(text: object) -> str:
    return html.escape(str(text), quote=True)


MISSING_POINTS = [
    "Actual implementation of reusable data ingestion and cleaning utilities",
    "Feature engineering pipeline with time features and lag features",
    "30-day ARIMA demand forecasting model and saved model artifact",
    "XGBoost churn prediction pipeline with preprocessing and ROC-AUC evaluation",
    "Generated prediction output files for churn and forecasting",
    "FastAPI prediction endpoints for demand and churn use cases",
    "Database persistence models for forecasts and churn predictions",
    "Streamlit dashboard pages for trends, forecast studio, and churn predictor",
    "Docker and docker-compose setup with API, dashboard, PostgreSQL, and Redis",
    "Basic smoke test for API import and project readiness",
]

WEEKS = [
    (
        "5",
        "30 March",
        "4 April",
        "Implemented the core data pipeline for NeuralRetail. Raw churn and time-series datasets were loaded, cleaned, and saved into the processed data layer. Reusable ingestion helpers were created for CSV validation, duplicate removal, missing value handling, text trimming, and date conversion. Feature engineering was expanded with time-based features such as day, month, weekday, week of year, weekend flag, and lag features for forecasting.",
    ),
    (
        "6",
        "6 April",
        "11 April",
        "Built the working machine learning layer. The forecasting module trained an ARIMA model for a 30-day future horizon and saved predictions. The churn module trained an XGBoost classifier with preprocessing for numeric and categorical customer features. Model artifacts were saved using Joblib, and prediction CSV files were generated for review and reuse.",
    ),
    (
        "7",
        "13 April",
        "18 April",
        "Developed the backend serving layer using FastAPI. Added health, demand forecasting, and churn prediction routes. Integrated saved model loading with caching, request and response schemas using Pydantic, fallback handling for forecast generation, and database table creation for storing demand forecasts and churn predictions through SQLAlchemy.",
    ),
    (
        "8",
        "20 April",
        "25 April",
        "Completed the user-facing dashboard and deployment foundation. A Streamlit dashboard was created with pages for historical trends, 30-day forecasts, and customer churn risk scoring. Dockerfile and docker-compose configuration were prepared for API, dashboard, PostgreSQL, and Redis services. A smoke test was added to verify FastAPI import and application readiness.",
    ),
]

PROJECT_FACTS = [
    ("Project name", "NeuralRetail - AI Sales Intelligence Platform"),
    ("Raw datasets", "Churn: 7,043 rows; Temperature/time-series: 3,650 rows"),
    ("Processed outputs", "Cleaned churn data, featured time-series data, churn predictions, forecast predictions"),
    ("Models", "ARIMA for 30-day forecasting; XGBoost classifier for churn prediction"),
    ("Serving", "FastAPI endpoints for /health, /predict/demand, and /predict/churn"),
    ("Dashboard", "Streamlit pages for trends intelligence, forecast studio, and churn predictor"),
    ("Deployment", "Dockerfile and docker-compose with API, dashboard, PostgreSQL, and Redis"),
]


def w_p(text: str, style: str | None = None) -> str:
    style_xml = f'<w:pPr><w:pStyle w:val="{style}"/></w:pPr>' if style else ""
    return f"<w:p>{style_xml}<w:r><w:t xml:space=\"preserve\">{esc(text)}</w:t></w:r></w:p>"


def w_bullet(text: str) -> str:
    return (
        '<w:p><w:pPr><w:ind w:left="720" w:hanging="360"/></w:pPr>'
        f'<w:r><w:t xml:space="preserve">• {esc(text)}</w:t></w:r></w:p>'
    )


def w_table(rows: list[list[str]]) -> str:
    cells = []
    for row in rows:
        tds = []
        for value in row:
            tds.append(
                "<w:tc><w:tcPr><w:tcW w:w=\"2400\" w:type=\"dxa\"/></w:tcPr>"
                f"{w_p(value)}</w:tc>"
            )
        cells.append("<w:tr>" + "".join(tds) + "</w:tr>")
    return "<w:tbl><w:tblPr><w:tblStyle w:val=\"TableGrid\"/><w:tblW w:w=\"0\" w:type=\"auto\"/></w:tblPr>" + "".join(cells) + "</w:tbl>"


def build_docx() -> None:
    body = []
    body.append(w_p("Internship Progress Report - Remaining Work", "Title"))
    body.append(w_p("Project: NeuralRetail - AI Sales Intelligence Platform", "Subtitle"))
    body.append(w_p("Student: Mansi Arun Patil | Roll No.: BT42030 | Course: Final Year B.Tech CSE | Academic Year: 2025-26"))
    body.append(w_p("Based on the existing Progress Report-3 and Review III PDFs, Weeks 1-4 already covered project setup, data cleaning, basic ML, forecasting concepts, churn/segmentation concepts, Streamlit introduction, FastAPI basics, Docker basics, and documentation. The following points were missing and are now included as the remaining project progress."))

    body.append(w_p("Missing Points Covered in This Remaining Report", "Heading1"))
    for point in MISSING_POINTS:
        body.append(w_bullet(point))

    body.append(w_p("Weekly Progress Continuation", "Heading1"))
    rows = [["Week", "From", "To", "Brief weekly report about work done / observations made"]]
    rows.extend([[week, start, end, text] for week, start, end, text in WEEKS])
    body.append(w_table(rows))

    body.append(w_p("Project Outcome Summary", "Heading1"))
    for key, value in PROJECT_FACTS:
        body.append(w_bullet(f"{key}: {value}"))

    body.append(w_p("Remaining / Future Scope", "Heading1"))
    for point in [
        "Add MLflow experiment tracking and model registry workflow.",
        "Add Evidently-based drift monitoring for model and data quality checks.",
        "Improve API tests with endpoint-level request/response validation.",
        "Add authentication and role-based access before production deployment.",
        "Replace sample temperature data with real retail sales/demand data when available.",
    ]:
        body.append(w_bullet(point))

    body.append(w_p("Assessment / Remarks of Training Officer", "Heading1"))
    body.append(w_p("Attendance: ________   Conduct/Discipline: ________   Progress: ________   Motivation: ________   Co-operation: ________"))
    body.append(w_p("Grade Assigned: ________"))
    body.append(w_p("Signature of Student: ____________________        Signature of Concerned Officer with Seal: ____________________"))

    document = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:body>
    {''.join(body)}
    <w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="720" w:right="720" w:bottom="720" w:left="720"/></w:sectPr>
  </w:body>
</w:document>"""
    styles = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
<w:style w:type="paragraph" w:styleId="Normal"><w:name w:val="Normal"/><w:rPr><w:rFonts w:ascii="Aptos" w:hAnsi="Aptos"/><w:sz w:val="22"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:rPr><w:b/><w:color w:val="0F172A"/><w:sz w:val="40"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Subtitle"><w:name w:val="Subtitle"/><w:rPr><w:color w:val="0F766E"/><w:sz w:val="26"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:rPr><w:b/><w:color w:val="0F766E"/><w:sz w:val="28"/></w:rPr></w:style>
<w:style w:type="table" w:styleId="TableGrid"><w:name w:val="Table Grid"/><w:tblPr><w:tblBorders><w:top w:val="single" w:sz="4" w:color="94A3B8"/><w:left w:val="single" w:sz="4" w:color="94A3B8"/><w:bottom w:val="single" w:sz="4" w:color="94A3B8"/><w:right w:val="single" w:sz="4" w:color="94A3B8"/><w:insideH w:val="single" w:sz="4" w:color="94A3B8"/><w:insideV w:val="single" w:sz="4" w:color="94A3B8"/></w:tblBorders></w:tblPr></w:style>
</w:styles>"""
    with zipfile.ZipFile(DOCX_PATH, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", """<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/><Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/></Types>""")
        z.writestr("_rels/.rels", """<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>""")
        z.writestr("word/_rels/document.xml.rels", """<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>""")
        z.writestr("word/document.xml", document)
        z.writestr("word/styles.xml", styles)


def shape_text(x, y, w, h, text, size=24, color="FFFFFF", bold=False, align="l", fill=None, line=None):
    name = esc(text[:30] or "Text")
    fill_xml = '<a:noFill/>' if fill is None else f'<a:solidFill><a:srgbClr val="{fill}"/></a:solidFill>'
    line_xml = '<a:ln><a:noFill/></a:ln>' if line is None else f'<a:ln w="12700"><a:solidFill><a:srgbClr val="{line}"/></a:solidFill></a:ln>'
    b = ' b="1"' if bold else ""
    return f"""
    <p:sp>
      <p:nvSpPr><p:cNvPr id="{shape_text.counter}" name="{name}"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr>
      <p:spPr><a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{w}" cy="{h}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom>{fill_xml}{line_xml}</p:spPr>
      <p:txBody><a:bodyPr wrap="square" lIns="91440" tIns="45720" rIns="91440" bIns="45720"/><a:lstStyle/><a:p><a:pPr algn="{align}"/><a:r><a:rPr lang="en-US" sz="{size*100}"{b}><a:solidFill><a:srgbClr val="{color}"/></a:solidFill><a:latin typeface="Aptos"/></a:rPr><a:t>{esc(text)}</a:t></a:r></a:p></p:txBody>
    </p:sp>"""


shape_text.counter = 10


def rect(x, y, w, h, fill, line=""):
    shape_text.counter += 1
    line_xml = '<a:ln><a:noFill/></a:ln>' if not line else f'<a:ln w="12700"><a:solidFill><a:srgbClr val="{line}"/></a:solidFill></a:ln>'
    return f"""<p:sp><p:nvSpPr><p:cNvPr id="{shape_text.counter}" name="Block"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr><p:spPr><a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{w}" cy="{h}"/></a:xfrm><a:prstGeom prst="roundRect"><a:avLst/></a:prstGeom><a:solidFill><a:srgbClr val="{fill}"/></a:solidFill>{line_xml}</p:spPr><p:txBody><a:bodyPr/><a:lstStyle/><a:p/></p:txBody></p:sp>"""


def bullet_block(x, y, w, title, bullets, accent="2DD4BF"):
    parts = [rect(x, y, w, 420000 + len(bullets) * 380000, "172033", "334155")]
    shape_text.counter += 1
    parts.append(shape_text(x + 120000, y + 70000, w - 240000, 260000, title, 22, accent, True))
    yy = y + 370000
    for b in bullets:
        shape_text.counter += 1
        parts.append(shape_text(x + 140000, yy, w - 280000, 300000, "• " + b, 15, "E5E7EB"))
        yy += 340000
    return "".join(parts)


def slide_xml(title, subtitle, blocks, footer="NeuralRetail | Remaining Internship Review"):
    shape_text.counter = 10
    content = [rect(0, 0, 12192000, 6858000, "0B1220")]
    content.append(rect(0, 0, 12192000, 420000, "0F766E"))
    shape_text.counter += 1
    content.append(shape_text(520000, 650000, 9000000, 620000, title, 34, "FFFFFF", True))
    if subtitle:
        shape_text.counter += 1
        content.append(shape_text(540000, 1230000, 8500000, 360000, subtitle, 16, "A7F3D0"))
    content.extend(blocks)
    shape_text.counter += 1
    content.append(shape_text(520000, 6470000, 6000000, 220000, footer, 10, "94A3B8"))
    return f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sld xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"><p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>{''.join(content)}</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>"""


def build_pptx() -> None:
    slides = []
    slides.append(slide_xml("NeuralRetail", "Remaining Internship Progress and Review III Add-on | Mansi Arun Patil", [
        bullet_block(700000, 1850000, 5000000, "What this file adds", ["Continuation after Weeks 1-4", "Implemented ML, API, dashboard, DB, Docker", "Editable review-ready PPT"], "FBBF24"),
        bullet_block(6500000, 1850000, 4300000, "Core project theme", ["AI sales intelligence platform", "Forecast demand trends", "Predict customer churn risk"], "2DD4BF"),
    ]))
    slides.append(slide_xml("Gap After Existing Review III", "The PDFs covered learning and setup; these were the missing implementation points.", [
        bullet_block(600000, 1700000, 5200000, "Already covered", ["Project setup and data cleaning", "Basic ML and Prophet concepts", "Churn, segmentation, SHAP theory", "Intro to Streamlit, FastAPI, Docker"], "94A3B8"),
        bullet_block(6500000, 1700000, 5000000, "Missing in old files", ["Working models and artifacts", "Prediction API and database layer", "Operational dashboard pages", "Docker compose and testing evidence"], "FB7185"),
    ]))
    slides.append(slide_xml("Week 5: Data Pipeline", "Reusable ingestion, cleaning, and feature engineering were implemented.", [
        bullet_block(550000, 1650000, 3450000, "Input data", ["Churn data: 7,043 records", "Temperature series: 3,650 records", "Raw files stored in data/raw"], "38BDF8"),
        bullet_block(4300000, 1650000, 3450000, "Cleaning", ["Duplicate removal", "Missing value handling", "Text trimming and date conversion"], "2DD4BF"),
        bullet_block(8050000, 1650000, 3450000, "Features", ["Day, month, weekday", "Week of year and weekend flag", "Lag features for forecasting"], "FBBF24"),
    ]))
    slides.append(slide_xml("Week 6: Model Implementation", "The project moved from theory to trained models and generated outputs.", [
        bullet_block(650000, 1650000, 5000000, "Demand forecasting", ["ARIMA model trained on featured time-series data", "30-day forecast generated", "Model saved as arima_model.joblib"], "F97316"),
        bullet_block(6450000, 1650000, 5000000, "Churn prediction", ["XGBoost classifier with preprocessing pipeline", "Categorical encoding and numeric imputation", "Predictions saved for 1,409 test rows"], "2DD4BF"),
    ]))
    slides.append(slide_xml("Week 7: API and Database", "FastAPI exposes model outputs and prepares records for persistence.", [
        bullet_block(600000, 1650000, 3600000, "API routes", ["/health", "/predict/demand", "/predict/churn"], "38BDF8"),
        bullet_block(4500000, 1650000, 3600000, "Serving logic", ["Cached model loading", "Pydantic schemas", "Fallback forecast handling"], "2DD4BF"),
        bullet_block(8400000, 1650000, 3000000, "Database", ["DemandForecast table", "ChurnPrediction table", "SQLAlchemy session setup"], "FBBF24"),
    ]))
    slides.append(slide_xml("Week 8: Dashboard and Deployment", "A usable operational interface and container setup were completed.", [
        bullet_block(650000, 1650000, 5000000, "Streamlit dashboard", ["Trends Intelligence page", "Forecast Studio page", "Churn Predictor form", "Plotly visualizations and KPI cards"], "2DD4BF"),
        bullet_block(6450000, 1650000, 5000000, "Deployment readiness", ["Dockerfile for API container", "Compose services for API and dashboard", "PostgreSQL and Redis services", "Smoke test for API import"], "FBBF24"),
    ]))
    slides.append(slide_xml("Final Architecture and Outcomes", "NeuralRetail now has an end-to-end analytics flow.", [
        bullet_block(500000, 1550000, 2700000, "Data", ["Raw CSV", "Processed CSV", "Feature tables"], "38BDF8"),
        bullet_block(3500000, 1550000, 2700000, "Models", ["ARIMA forecast", "XGBoost churn", "Joblib artifacts"], "2DD4BF"),
        bullet_block(6500000, 1550000, 2700000, "Serving", ["FastAPI routes", "Database models", "Prediction outputs"], "FBBF24"),
        bullet_block(9500000, 1550000, 2200000, "UI", ["Streamlit dashboard", "Charts", "Risk scoring"], "FB7185"),
    ]))
    slides.append(slide_xml("Next Scope", "Future improvements for production-level internship continuation.", [
        bullet_block(900000, 1700000, 4700000, "Engineering improvements", ["Endpoint-level tests", "Authentication and access roles", "Deployment validation"], "38BDF8"),
        bullet_block(6500000, 1700000, 4300000, "MLOps improvements", ["MLflow tracking", "Drift monitoring with Evidently", "Use real retail sales data"], "2DD4BF"),
        shape_text(900000, 5450000, 9000000, 420000, "Thank you | Email: mansipatil71899@gmail.com | GitHub: github.com/patil-08", 18, "FFFFFF", True),
    ], footer="Mansi Arun Patil | Internship Review Add-on"))

    ct_overrides = "".join(
        f'<Override PartName="/ppt/slides/slide{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>'
        for i in range(1, len(slides) + 1)
    )
    slide_ids = "".join(f'<p:sldId id="{255+i}" r:id="rId{i}"/>' for i in range(1, len(slides) + 1))
    rels = "".join(
        f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide{i}.xml"/>'
        for i in range(1, len(slides) + 1)
    )
    with zipfile.ZipFile(PPTX_PATH, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", f"""<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>{ct_overrides}</Types>""")
        z.writestr("_rels/.rels", """<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="ppt/presentation.xml"/></Relationships>""")
        z.writestr("ppt/presentation.xml", f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?><p:presentation xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"><p:sldSz cx="12192000" cy="6858000" type="wide"/><p:sldIdLst>{slide_ids}</p:sldIdLst></p:presentation>""")
        z.writestr("ppt/_rels/presentation.xml.rels", f"""<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">{rels}</Relationships>""")
        for i, slide in enumerate(slides, 1):
            z.writestr(f"ppt/slides/slide{i}.xml", slide)


if __name__ == "__main__":
    build_docx()
    build_pptx()
    print(DOCX_PATH)
    print(PPTX_PATH)
