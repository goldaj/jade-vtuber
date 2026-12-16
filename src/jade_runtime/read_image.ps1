# Local, one-shot input. UTF-8 response on stdout only.
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$process = [System.Diagnostics.Process]::GetCurrentProcess()
$process.PriorityClass = 'Idle'
try {
    $mask = $process.ProcessorAffinity.ToInt64()
    $process.ProcessorAffinity = [IntPtr]($mask -band (-$mask))
} catch {
    # A host may already restrict affinity.
}
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$engineType = [Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder,Windows.Foundation,ContentType=WindowsRuntime]
$null = [Windows.Graphics.Imaging.SoftwareBitmap,Windows.Foundation,ContentType=WindowsRuntime]
$null = [Windows.Storage.Streams.InMemoryRandomAccessStream,Windows.Foundation,ContentType=WindowsRuntime]
$null = [Windows.Storage.Streams.DataWriter,Windows.Foundation,ContentType=WindowsRuntime]
$convertTask = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and $_.IsGenericMethod -and $_.GetParameters().Length -eq 1 -and
    $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation' + [char]96 + '1'
} | Select-Object -First 1

function Wait-JadeImageOperation($Operation, [type]$ResultType) {
    $task = $convertTask.MakeGenericMethod($ResultType).Invoke($null, @($Operation))
    return $task.GetAwaiter().GetResult()
}
$bytes = [Convert]::FromBase64String([Console]::In.ReadToEnd())
# A small regular grid describes broad areas, including the centre.
Add-Type -AssemblyName System.Drawing
$source = [IO.MemoryStream]::new($bytes)
$image = [Drawing.Bitmap]::new($source)
$thumb = [Drawing.Bitmap]::new($image, 18, 12)
$samples = @(for ($row = 0; $row -lt 12; $row++) {
    for ($column = 0; $column -lt 18; $column++) {
        $p = $thumb.GetPixel($column, $row)
        if ($p.A -lt 64) { -1 } else { $p.ToArgb() -band 0xffffff }
    }
})
$thumb.Dispose()
$image.Dispose()
$source.Dispose()
$stream = [Windows.Storage.Streams.InMemoryRandomAccessStream]::new()
$writer = [Windows.Storage.Streams.DataWriter]::new($stream)
$writer.WriteBytes($bytes)
$null = Wait-JadeImageOperation $writer.StoreAsync() ([UInt32])
$null = $writer.DetachStream()
$writer.Dispose()
$stream.Seek(0)
$decoder = Wait-JadeImageOperation ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
$bitmap = Wait-JadeImageOperation $decoder.GetSoftwareBitmapAsync() ([Windows.Graphics.Imaging.SoftwareBitmap])
$engine = $engineType::TryCreateFromUserProfileLanguages()
$lines = @()
if ($null -ne $engine) {
    try {
        $recognized = Wait-JadeImageOperation ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
        $lines = @($recognized.Lines | Select-Object -First 64 | ForEach-Object { $_.Text })
    } catch {
        $engine = $null
    }
}
$bitmap.Dispose()
$stream.Dispose()
[PSCustomObject]@{available = ($null -ne $engine); lines = $lines; samples = $samples} | ConvertTo-Json -Compress
