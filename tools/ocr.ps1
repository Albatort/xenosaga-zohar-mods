# OCR de Windows (Windows.Media.Ocr) : lit chaque PNG d'un dossier, écrit <dossier>\ocr.json { "fichier": "texte" }.
# Les lignes reconnues sont jointes par « \ » (retour à la ligne des sous-titres de x1).
#   powershell -File tools\ocr.ps1 <dossier> [langue]
param([string]$Dossier, [string]$Langue = "fr-FR")
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Runtime.WindowsRuntime
[void][Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType = WindowsRuntime]
[void][Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime]
[void][Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics, ContentType = WindowsRuntime]
[void][Windows.Globalization.Language, Windows.Globalization, ContentType = WindowsRuntime]
$asTask = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
        $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
function Wait-Op($op, [Type]$type) {
    $t = $asTask.MakeGenericMethod($type).Invoke($null, @($op))
    $t.Wait(-1) | Out-Null
    $t.Result
}
$engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage([Windows.Globalization.Language]::new($Langue))
$res = [ordered]@{}
foreach ($f in Get-ChildItem -Path $Dossier -Filter *.png | Sort-Object Name) {
    $file = Wait-Op ([Windows.Storage.StorageFile]::GetFileFromPathAsync($f.FullName)) ([Windows.Storage.StorageFile])
    $stream = Wait-Op ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
    $dec = Wait-Op ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
    $bmp = Wait-Op ($dec.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
    $r = Wait-Op ($engine.RecognizeAsync($bmp)) ([Windows.Media.Ocr.OcrResult])
    $res[$f.Name] = (($r.Lines | ForEach-Object { $_.Text }) -join "\")
    $stream.Dispose()
}
$json = $res | ConvertTo-Json
[System.IO.File]::WriteAllText((Join-Path $Dossier "ocr.json"), $json, (New-Object System.Text.UTF8Encoding $false))
"$($res.Count) images lues"
