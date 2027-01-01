# Windows' built-in text reader on every png in a folder -> "file<TAB>x<TAB>y<TAB>w<TAB>h<TAB>text" per line
param([string]$dir,[string]$out)
Add-Type -AssemblyName System.Runtime.WindowsRuntime
[void][Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime]; [void][Windows.Storage.StorageFile,Windows.Storage,ContentType=WindowsRuntime]; [void][Windows.Graphics.Imaging.BitmapDecoder,Windows.Graphics,ContentType=WindowsRuntime]
$as=([System.WindowsRuntimeSystemExtensions].GetMethods()|?{$_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'})[0]
function Wait-Op($op,$t){ $k=$as.MakeGenericMethod($t).Invoke($null,@($op)); $k.Wait(); $k.Result }
$en=[Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage([Windows.Globalization.Language,Windows.Globalization,ContentType=WindowsRuntime]::new('en-US')); $sb=New-Object Text.StringBuilder
$sw=[Diagnostics.Stopwatch]::StartNew(); $n=0
foreach($f in Get-ChildItem $dir -Filter *.png | Sort-Object Name){ $n++
 $s=Wait-Op ([Windows.Storage.StorageFile]::GetFileFromPathAsync($f.FullName)) ([Windows.Storage.StorageFile]); $st=Wait-Op ($s.OpenAsync(0)) ([Windows.Storage.Streams.IRandomAccessStream,Windows.Storage.Streams,ContentType=WindowsRuntime])
 $d=Wait-Op ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($st)) ([Windows.Graphics.Imaging.BitmapDecoder]); $b=Wait-Op ($d.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap,Windows.Graphics,ContentType=WindowsRuntime])
 $r=Wait-Op ($en.RecognizeAsync($b)) ([Windows.Media.Ocr.OcrResult]); $st.Dispose()
 foreach($l in $r.Lines){ foreach($w in $l.Words){ $q=$w.BoundingRect; [void]$sb.AppendLine(("{0}`t{1:0}`t{2:0}`t{3:0}`t{4:0}`t{5}" -f $f.BaseName,$q.X,$q.Y,$q.Width,$q.Height,$w.Text)) } } }
[IO.File]::WriteAllText($out,$sb.ToString()); "$n images in $($sw.ElapsedMilliseconds) ms"
