# Rebuild the mobile copies from the approved, locally hydrated Git LFS artwork.
# The browser and the gateway never need FFmpeg or access to the master PNGs.
param([string]$FFmpeg = 'ffmpeg')

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$source = Join-Path $root 'jade-modeling/assets/scenes/bedroom/exterior'
$target = Join-Path $root 'src/jade_runtime/mobile_web/exterior'
$files = Get-ChildItem -LiteralPath $source -File -Recurse -Filter '*.png'
if ($files.Count -ne 96 -or ($files | Where-Object { $_.Length -lt 1024 })) {
    throw 'Expected all 96 approved PNGs. Fetch their Git LFS contents first.'
}
foreach ($file in $files) {
    $relative = $file.FullName.Substring($source.Length + 1)
    $destination = Join-Path $target ([IO.Path]::ChangeExtension($relative, '.webp'))
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $destination) | Out-Null
    & $FFmpeg -nostdin -loglevel error -threads 1 -i $file.FullName -filter_threads 1 `
        -vf 'scale=448:672:flags=lanczos,format=yuv420p' -frames:v 1 -threads 1 `
        -c:v libwebp -quality 88 -compression_level 6 -y $destination
    if ($LASTEXITCODE -ne 0) { throw "Cannot encode $relative" }
}
Write-Output "Encoded $($files.Count) bedroom exteriors."
