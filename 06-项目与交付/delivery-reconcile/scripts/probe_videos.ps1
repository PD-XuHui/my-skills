# 采集成片实测时长 + 抽样帧 OCR 文字
# 用法：
#   pwsh -File probe_videos.ps1 -Dir 成片目录 -Out probe.json -Step 4
#   pwsh -File probe_videos.ps1 -Dir . -Out probe.json -Ff "C:\path\to\ffmpeg.exe"
# 输出 JSON：{ scannedAt, files:[{ name, path, dur, ocr:[{t,text}] }] }
# 说明：时长以 ffmpeg 实测为准，不信任文件名；OCR 用于判断是否还在用旧口径。

param(
    [Parameter(Mandatory = $true)][string]$Dir,
    [Parameter(Mandatory = $true)][string]$Out,
    [double]$Step = 4.0,
    [string]$Ff = "",
    [string]$Lang = 'zh-Hans-CN',
    [string[]]$Ext = @('.mp4', '.mov', '.m4v', '.MP4', '.MOV')
)

$ErrorActionPreference = 'Continue'

if (-not $Ff) {
    $cmd = Get-Command ffmpeg -ErrorAction SilentlyContinue
    if ($cmd) { $Ff = $cmd.Source }
}
if (-not $Ff -or -not (Test-Path $Ff)) {
    Write-Error "找不到 ffmpeg。请用 -Ff 指定路径（可用 imageio-ffmpeg 自带的二进制）。"
    exit 1
}

Add-Type -AssemblyName System.Runtime.WindowsRuntime
[Windows.Media.Ocr.OcrEngine, Windows.Media.Ocr, ContentType = WindowsRuntime] | Out-Null
[Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics.Imaging, ContentType = WindowsRuntime] | Out-Null
[Windows.Graphics.Imaging.SoftwareBitmap, Windows.Graphics.Imaging, ContentType = WindowsRuntime] | Out-Null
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

$engine = $null
try {
    $langObj = New-Object Windows.Globalization.Language($Lang)
    $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage($langObj)
} catch { $engine = $null }
if ($null -eq $engine) { Write-Host "警告：OCR 引擎不可用，将只采集时长。" }

$files = Get-ChildItem -LiteralPath $Dir -Recurse -File | Where-Object { $Ext -contains $_.Extension }
Write-Host ("待检测: " + $files.Count + " 个视频")

$tmpDir = Join-Path ([System.IO.Path]::GetTempPath()) ("probe_" + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Force -Path $tmpDir | Out-Null

$out = New-Object System.Collections.ArrayList
foreach ($f in $files) {
    $info = & $Ff -hide_banner -i $f.FullName 2>&1 | Out-String
    $m = [regex]::Match($info, 'Duration:\s*(\d+):(\d+):(\d+\.\d+)')
    if (-not $m.Success) {
        [void]$out.Add([ordered]@{ name = $f.Name; path = $f.FullName; dur = $null; ocr = @(); error = "无法读取时长" })
        Write-Host ("  [skip] " + $f.Name)
        continue
    }
    $dur = [double]$m.Groups[1].Value * 3600 + [double]$m.Groups[2].Value * 60 + [double]$m.Groups[3].Value

    $samples = New-Object System.Collections.ArrayList
    if ($null -ne $engine) {
        $ss = 1.0
        $guard = 0
        while ($ss -lt $dur -and $guard -lt 40) {
            $guard++
            $img = Join-Path $tmpDir ("f_{0:D5}.png" -f ([int]($ss * 100)))
            & $Ff -hide_banner -loglevel error -ss $ss -i $f.FullName -frames:v 1 -y $img 2>&1 | Out-Null
            if (Test-Path $img) {
                try {
                    $fs = [System.IO.File]::OpenRead($img)
                    $ras = [System.IO.WindowsRuntimeStreamExtensions]::AsRandomAccessStream($fs)
                    $decoder = Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($ras)) ([Windows.Graphics.Imaging.BitmapDecoder])
                    $bmp = Await ($decoder.GetSoftwareBitmapAsync([Windows.Graphics.Imaging.BitmapPixelFormat]::Bgra8, [Windows.Graphics.Imaging.BitmapAlphaMode]::Premultiplied)) ([Windows.Graphics.Imaging.SoftwareBitmap])
                    $ocr = Await ($engine.RecognizeAsync($bmp)) ([Windows.Media.Ocr.OcrResult])
                    $txt = (($ocr.Lines | ForEach-Object { $_.Text }) -join ' ') -replace '\s+', ''
                    if ($txt) { [void]$samples.Add([ordered]@{ t = [math]::Round($ss, 1); text = $txt }) }
                    $bmp.Dispose(); $ras.Dispose(); $fs.Dispose()
                } catch { }
                Remove-Item $img -Force -ErrorAction SilentlyContinue
            }
            $ss += $Step
        }
    }

    [void]$out.Add([ordered]@{ name = $f.Name; path = $f.FullName; dur = [math]::Round($dur, 1); ocr = $samples })
    Write-Host ("  " + $f.Name + "  " + [math]::Round($dur, 1) + "s  ocr=" + $samples.Count)
}

Remove-Item $tmpDir -Recurse -Force -ErrorAction SilentlyContinue

$json = $out | ConvertTo-Json -Depth 8
[System.IO.File]::WriteAllText($Out, $json, [System.Text.Encoding]::UTF8)
Write-Host ("Wrote " + $Out + " (" + $out.Count + " files)")
