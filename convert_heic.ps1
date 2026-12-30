Add-Type -AssemblyName PresentationCore
$src = "C:\Users\Personal\Downloads\IMG_0012.HEIC"
$dst = "d:\Sohail_Lab\report_sample.png"

try {
    $uri = [System.Uri]$src
    $decoder = [System.Windows.Media.Imaging.BitmapDecoder]::Create($uri, [System.Windows.Media.Imaging.BitmapCreateOptions]::None, [System.Windows.Media.Imaging.BitmapCacheOption]::OnLoad)
    $frame = $decoder.Frames[0]
    $encoder = New-Object System.Windows.Media.Imaging.PngBitmapEncoder
    $encoder.Frames.Add($frame)
    $stream = [System.IO.File]::Create($dst)
    $encoder.Save($stream)
    $stream.Close()
    Write-Host "SUCCESS: Converted to $dst"
} catch {
    Write-Host "ERROR: $_"
}
