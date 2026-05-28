$ErrorActionPreference = "Stop"

$out = Split-Path -Parent $MyInvocation.MyCommand.Path
$reportDocx = Join-Path $out "NeuralRetail_Internship_Progress_Report_4_openable.docx"
$reportPdf = Join-Path $out "NeuralRetail_Internship_Progress_Report_4_openable.pdf"
$pptxPath = Join-Path $out "NeuralRetail_Review_4_Remaining_Work_openable.pptx"
$pptPdf = Join-Path $out "NeuralRetail_Review_4_Remaining_Work_openable.pdf"

$student = "Mansi Arun Patil"
$roll = "BT42030"
$course = "Final Year B.Tech CSE"
$year = "2025-26"

$weeks = @(
    @("5", "30 March", "4 April", "Implemented the reusable data pipeline for NeuralRetail. Raw churn and time-series data were loaded, cleaned, validated, and saved in the processed layer. Reusable helpers were completed for duplicate removal, missing value handling, text trimming, date conversion, and safe CSV loading. Feature engineering was expanded with time features and lag features."),
    @("6", "6 April", "11 April", "Built the working machine learning layer. The demand forecasting module trained an ARIMA model and generated a 30-day forecast output. The churn prediction module trained an XGBoost pipeline with numeric and categorical preprocessing, ROC-AUC based evaluation, saved Joblib model artifacts, and generated churn prediction CSV output."),
    @("7", "13 April", "18 April", "Developed the backend serving layer using FastAPI. Added health, demand forecast, and churn prediction endpoints. Integrated saved model loading, Pydantic request/response schemas, fallback forecast handling, SQLAlchemy database setup, and persistence models for forecast and churn prediction records."),
    @("8", "20 April", "25 April", "Completed the user-facing dashboard and deployment foundation. A Streamlit dashboard was created for trend intelligence, forecast studio, and churn prediction. Dockerfile and docker-compose services were prepared for API, dashboard, PostgreSQL, and Redis. A smoke test was added for application readiness.")
)

$slides = @(
    @("Internship Review - IV", @("Intern @ The Skybrisk", "B.Tech CSE", "Maharashtra Institute of Technology, Chh. Sambhajinagar", "Department of Computer Science and Engineering", $student)),
    @("Week 5 (30 March - 4 April)", @("Implemented reusable data ingestion and cleaning pipeline", "Saved cleaned churn and time-series files in processed layer", "Added time features: day, month, weekday, week of year", "Added lag features for forecasting preparation")),
    @("Week 6 (6 April - 11 April)", @("Trained ARIMA demand forecasting model", "Generated 30-day forecast predictions", "Trained XGBoost churn prediction pipeline", "Saved model artifacts and prediction CSV files")),
    @("Week 7 (13 April - 18 April)", @("Created FastAPI endpoints for health, demand, and churn", "Used Pydantic schemas for API request and response validation", "Connected model loading with cached serving logic", "Added SQLAlchemy database models for prediction storage")),
    @("Week 8 (20 April - 25 April)", @("Completed Streamlit dashboard for NeuralRetail", "Added trend, forecast, and churn predictor pages", "Prepared Docker and docker-compose services", "Added API smoke test and final project documentation")),
    @("Thank you!", @("Email: mansipatil71899@gmail.com", "LinkedIn: https://www.linkedin.com/in/mansi-patil-6343992b8", "GitHub: https://github.com/patil-08", "Looking forward to learning and growing together during this internship."))
)

function Release-ComObject($obj) {
    if ($null -ne $obj) {
        [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($obj)
    }
}

$word = $null
$doc = $null
try {
    $word = New-Object -ComObject Word.Application
    $word.Visible = $false
    $doc = $word.Documents.Add()
    $selection = $word.Selection
    $selection.ParagraphFormat.Alignment = 1
    $selection.Font.Bold = $true
    $selection.Font.Size = 14
    $selection.TypeText("G. S. Mandal's`rMAHARASHTRA INSTITUTE OF TECHNOLOGY`r(An Autonomous Institute)`r")
    $selection.Font.Bold = $false
    $selection.Font.Size = 10
    $selection.TypeText("Accredited with Grade A by NAAC`rApproved by All India Council for Technical Education (AICTE), New Delhi`rPermanently Affiliated to Dr. Babasaheb Ambedkar Marathwada University, Aurangabad.`r`r")
    $selection.Font.Bold = $true
    $selection.Font.Size = 12
    $selection.TypeText("Training, Placement and Entrepreneurship Cell`rForm No.3 (Internship Progress Report)`r`r")
    $selection.ParagraphFormat.Alignment = 0
    $selection.Font.Bold = $false
    $selection.Font.Size = 10
    $selection.TypeText("Name of the student: $student`t`tRoll No. $roll`rCourse: $course`t`tAcademic Year: $year`r`r")

    $range = $selection.Range
    $table = $doc.Tables.Add($range, 5, 4)
    $table.Borders.Enable = $true
    $table.Cell(1,1).Range.Text = "Week No."
    $table.Cell(1,2).Range.Text = "From"
    $table.Cell(1,3).Range.Text = "To"
    $table.Cell(1,4).Range.Text = "Brief Weekly Report about the work done and or observations made"
    for ($i = 1; $i -le 4; $i++) {
        $row = $i + 1
        $table.Cell($row,1).Range.Text = $weeks[$i-1][0]
        $table.Cell($row,2).Range.Text = $weeks[$i-1][1]
        $table.Cell($row,3).Range.Text = $weeks[$i-1][2]
        $table.Cell($row,4).Range.Text = $weeks[$i-1][3]
    }
    $table.Rows.Item(1).Range.Bold = $true
    $table.Range.Font.Size = 9
    $table.Columns.Item(1).Width = 50
    $table.Columns.Item(2).Width = 70
    $table.Columns.Item(3).Width = 70
    $table.Columns.Item(4).Width = 330
    $selection.EndKey(6) | Out-Null
    $selection.TypeParagraph()
    $selection.Font.Size = 9
    $selection.TypeText("N.B.: Additional information, if any, may please be written on separate sheet.`r`r")
    $selection.Font.Bold = $true
    $selection.TypeText("ASSESSMENT/REMARK OF THE TRAINING OFFICER ON THE BASIS OF WORK PERFORMED BY THE INTERN`r")
    $selection.Font.Bold = $false
    $selection.TypeText("CRITERIA: ATTENDANCE | CONDUCT/DISCIPLINE | PROGRESS | MOTIVATION | CO-OPERATION`r")
    $selection.TypeText("*GRADE ASSIGNED: A=EXCELLENT, B=GOOD, C=FAIR, D=AVERAGE, E=POOR`r`r")
    $selection.TypeText("Signature of the student`t`t`tSignature of the concerned officer with seal")

    $doc.SaveAs([ref]$reportDocx, [ref]16)
    $doc.ExportAsFixedFormat($reportPdf, 17)
}
finally {
    if ($doc) { $doc.Close($false) | Out-Null }
    if ($word) { $word.Quit() | Out-Null }
    Release-ComObject $doc
    Release-ComObject $word
}

$ppt = $null
$presentation = $null
try {
    $ppt = New-Object -ComObject PowerPoint.Application
    $ppt.Visible = 1
    $ppt.WindowState = 2
    $presentation = $ppt.Presentations.Add()
    $presentation.PageSetup.SlideSize = 13
    $presentation.PageSetup.SlideWidth = 960
    $presentation.PageSetup.SlideHeight = 540

    for ($i = 0; $i -lt $slides.Count; $i++) {
        $slide = $presentation.Slides.Add($i + 1, 12)
        $bgTop = $slide.Shapes.AddShape(1, 0, 0, 960, 36)
        $bgTop.Fill.ForeColor.RGB = 13952729
        $bgTop.Line.Visible = 0
        $bgBottom = $slide.Shapes.AddShape(1, 0, 504, 960, 36)
        $bgBottom.Fill.ForeColor.RGB = 13952729
        $bgBottom.Line.Visible = 0
        $titleBox = $slide.Shapes.AddTextbox(1, 70, 72, 760, 68)
        $titleBox.TextFrame.TextRange.Text = $slides[$i][0]
        $titleBox.TextFrame.TextRange.Font.Name = "Aptos Display"
        $titleBox.TextFrame.TextRange.Font.Size = 28
        $titleBox.TextFrame.TextRange.Font.Bold = -1
        $titleBox.TextFrame.TextRange.Font.Color.RGB = 1644561

        $y = 160
        foreach ($line in $slides[$i][1]) {
            $prefix = ""
            if ($i -gt 0 -and $i -lt ($slides.Count - 1)) { $prefix = [char]0x2022 + " " }
            $box = $slide.Shapes.AddTextbox(1, 95, $y, 760, 42)
            $box.TextFrame.TextRange.Text = "$prefix$line"
            $box.TextFrame.TextRange.Font.Name = "Aptos"
            $box.TextFrame.TextRange.Font.Size = 20
            $box.TextFrame.TextRange.Font.Color.RGB = 1644561
            if ($i -eq 0 -and $line -eq $student) {
                $box.TextFrame.TextRange.Font.Bold = -1
            }
            $y += 54
        }
    }

    $presentation.SaveAs($pptxPath, 24)
    $presentation.SaveAs($pptPdf, 32)
}
finally {
    if ($presentation) { $presentation.Close() | Out-Null }
    if ($ppt) { $ppt.Quit() | Out-Null }
    Release-ComObject $presentation
    Release-ComObject $ppt
}

Write-Host $reportPdf
Write-Host $pptxPath
Write-Host $pptPdf
