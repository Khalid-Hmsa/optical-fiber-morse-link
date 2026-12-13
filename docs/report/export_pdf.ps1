# Updates the table of contents / lists in the .docx with Word, then saves a PDF next to it.
$dir = Split-Path -Parent $MyInvocation.MyCommand.Path
$docx = Join-Path $dir "Optical_Fiber_Link_Report.docx"
$pdf = Join-Path $dir "Optical_Fiber_Link_Report.pdf"
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0                   # no hidden dialogs that would hang the export
try {
    $d = $word.Documents.Open($docx, $false, $false, $false)
    $d.Fields.Update() | Out-Null
    foreach ($t in $d.TablesOfContents) { $t.Update() | Out-Null }
    foreach ($t in $d.TablesOfFigures) { $t.Update() | Out-Null }
    $d.Fields.Update() | Out-Null
    $d.Save()
    $d.ExportAsFixedFormat($pdf, 17)
    $d.Close()
    "PDF written: $pdf"
} finally {
    $word.Quit()
}
