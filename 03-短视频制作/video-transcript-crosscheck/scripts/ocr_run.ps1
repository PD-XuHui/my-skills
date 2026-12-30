# Windows 内置 OCR 批量识别（WinRT Windows.Media.Ocr）
# 用法：
#   pwsh -File ocr_run.ps1 -InDir frames -OutFile ocr.json -Lang zh-Hans-CN -Pattern "t*.jpg"
# 输出 JSON：[{ t, file, lines:[{text,x,y,w,h}] }]
# 说明：时间码由文件名 t{秒*10:05d} 反解，故抽帧脚本的命名不可改。

param(
    [Parameter(Mandatory = $true)][string]$InDir,
    [Parameter(Mandatory = $true)][string]$OutFile,
    [string]$Lang = 'zh-Hans-CN',
    [string]$Pattern = 't*.jpg'
)

Add-Type -AssemblyName System.Runtime.WindowsRuntime

[Windows.Media.Ocr.OcrEngine, Windows.Media.Ocr, ContentType = WindowsRuntime] | Out-Null
[Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics.Imaging, ContentType = WindowsRuntime] | Out-Null
[Windows.Graphics.Imaging.SoftwareBitmap, Windows.Graphics.Imaging, ContentType = WindowsRuntime] | Out-Null
[Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime] | Out-Null
[Windows.Storage.FileAccessMode, Windows.Storage, ContentType = WindowsRuntime] | Out-Null
[Windows.Graphics.Imaging.BitmapPixelFormat, Windows.Graphics.Imaging, ContentType = WindowsRuntime] | Out-Null
[Windows.Graphics.Imaging.BitmapAlphaMode, Windows.Graphics.Imaging, ContentType = WindowsRuntime] | Out-Null
[Windows.Globalization.Language, Windows.Globalization, ContentType = WindowsRuntime] | Out-Null

$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
        $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and
        $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
    })[0]

function Await($WinRtTask, $ResultType) {
    $asTask = $asTaskGeneric.MakeGenericMethod($ResultType)
    $netTask = $asTask.Invoke($null, @($WinRtTask))
    $netTask.Wait(-1) | Out-Null
    $netTask.Result
}

$langObj = New-Object Windows.Globalization.Language($Lang)
$engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage($langObj)
if ($null -eq $engine) {
    Write-Error "该语言无可用 OCR 引擎：$Lang（请确认系统已安装对应语言包）"
    exit 1
}

$files = Get-ChildItem -LiteralPath $InDir -Filter $Pattern | Sort-Object Name
Write-Host ("OCR files: " + $files.Count)
if ($files.Count -eq 0) { Write-Error "未找到匹配文件：$Pattern"; exit 1 }

$results = New-Object System.Collections.ArrayList
$i = 0
foreach ($f in $files) {
    $i++
    if ($i % 25 -eq 0) { Write-Host ("  ... " + $i + "/" + $files.Count) }
    $m = [regex]::Match([System.IO.Path]::GetFileNameWithoutExtension($f.Name), '\d{4,6}')
    $t = if ($m.Success) { [int]$m.Value / 10.0 } else { 0 }
    try {
        $fs = [System.IO.File]::OpenRead($f.FullName)
        $ras = [System.IO.WindowsRuntimeStreamExtensions]::AsRandomAccessStream($fs)
        $decoder = Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($ras)) ([Windows.Graphics.Imaging.BitmapDecoder])
        $bmp = Await ($decoder.GetSoftwareBitmapAsync([Windows.Graphics.Imaging.BitmapPixelFormat]::Bgra8, [Windows.Graphics.Imaging.BitmapAlphaMode]::Premultiplied)) ([Windows.Graphics.Imaging.SoftwareBitmap])
        $ocr = Await ($engine.RecognizeAsync($bmp)) ([Windows.Media.Ocr.OcrResult])
        $lines = New-Object System.Collections.ArrayList
        foreach ($ln in $ocr.Lines) {
            $minX = 1e9; $minY = 1e9; $maxX = -1e9; $maxY = -1e9
            foreach ($w in $ln.Words) {
                $r = $w.BoundingRect
                if ($r.X -lt $minX) { $minX = $r.X }
                if ($r.Y -lt $minY) { $minY = $r.Y }
                if (($r.X + $r.Width) -gt $maxX) { $maxX = $r.X + $r.Width }
                if (($r.Y + $r.Height) -gt $maxY) { $maxY = $r.Y + $r.Height }
            }
            [void]$lines.Add([ordered]@{
                    text = $ln.Text
                    x    = [math]::Round($minX)
                    y    = [math]::Round($minY)
                    w    = [math]::Round($maxX - $minX)
                    h    = [math]::Round($maxY - $minY)
                })
        }
        [void]$results.Add([ordered]@{ t = [math]::Round($t, 1); file = $f.Name; lines = $lines })
        $bmp.Dispose()
        $ras.Dispose()
        $fs.Dispose()
    } catch {
        try { if ($fs) { $fs.Dispose() } } catch {}
        [void]$results.Add([ordered]@{ t = [math]::Round($t, 1); file = $f.Name; error = $_.Exception.Message; lines = @() })
    }
}

$json = $results | ConvertTo-Json -Depth 6 -Compress
[System.IO.File]::WriteAllText($OutFile, $json, [System.Text.Encoding]::UTF8)
Write-Host ("Wrote " + $OutFile + " (" + $results.Count + " frames)")
