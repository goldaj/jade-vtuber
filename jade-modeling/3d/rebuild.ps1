[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$OutputDirectory,
    [string]$Blender = 'D:\Codex\tools\blender\blender-4.5.17-windows-x64\blender.exe',
    [string]$Python = 'python'
)

$ErrorActionPreference = 'Stop'
$out = [IO.Path]::GetFullPath($OutputDirectory)
# A build output may itself have been edited in Blender. Produce a new pair together.
if (Test-Path -LiteralPath $out) {
    throw "Le dossier de sortie existe déjà. Choisir un nouveau chemin pour cette construction : $out"
}
if (-not (Test-Path -LiteralPath $Blender -PathType Leaf)) {
    throw "Blender introuvable : $Blender"
}
$parent = [IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($out)).FullName
$stage = Join-Path $parent ('.jade-build-' + [guid]::NewGuid().ToString('N'))
[IO.Directory]::CreateDirectory($stage) | Out-Null
$oldTmp = $env:TMP
$oldTemp = $env:TEMP
try {
    $env:TMP = $stage
    $env:TEMP = $stage
    $source = Join-Path $stage 'source'
    $result = [IO.Directory]::CreateDirectory((Join-Path $stage 'result')).FullName
    & $Blender --background --factory-startup --python-exit-code 1 --python (Join-Path $PSScriptRoot 'art/build_model.py') -- --out $source
    if ($LASTEXITCODE -ne 0) { throw 'Échec de construction dans Blender.' }
    & $Python (Join-Path $PSScriptRoot 'motion/bake.py') (Join-Path $source 'jade-neutral.glb') (Join-Path $result 'jade.glb')
    if ($LASTEXITCODE -ne 0) { throw 'Échec du transfert des motions.' }
    Move-Item -LiteralPath (Join-Path $source 'jade.blend') -Destination $result
    [IO.Directory]::Move($result, $out)
    Write-Output "Source et modèle animé disponibles dans $out"
} finally {
    $env:TMP = $oldTmp
    $env:TEMP = $oldTemp
    $stagePath = [IO.Path]::GetFullPath($stage)
    if ([IO.Path]::GetDirectoryName($stagePath) -eq $parent -and
        [IO.Path]::GetFileName($stagePath) -match '^\.jade-build-[0-9a-f]{32}$') {
        Remove-Item -LiteralPath $stagePath -Recurse -Force
    }
}
