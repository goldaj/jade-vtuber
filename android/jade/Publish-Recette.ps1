[CmdletBinding()]
param(
    [string] $Sdk = $env:ANDROID_SDK_ROOT,
    [string] $JavaHome = $env:JAVA_HOME,
    [string] $PrivateDir = 'D:\Codex\private\jade-android',
    [string] $Profile = 'D:\Jade\control\control.json',
    [string] $Work = 'D:\Codex\tmp',
    [string] $Python = 'python',
    [string] $Salon = '',
    [switch] $Initialize
)
$ErrorActionPreference = 'Stop'
if ([Environment]::OSVersion.Platform -ne [PlatformID]::Win32NT) { throw 'Profil Windows requis.' }
if (!$Sdk -or !$JavaHome) { throw 'Indiquer -Sdk et -JavaHome.' }
$conf = Get-Content -LiteralPath $Profile -Raw -Encoding UTF8 | ConvertFrom-Json
if (!$conf.private_dir -or ![IO.Path]::IsPathRooted($conf.private_dir)) { throw 'Profil de recette invalide.' }
$root = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..')).TrimEnd('\') + '\'
$private = [IO.Path]::GetFullPath($PrivateDir)
$output = Join-Path $conf.private_dir 'android'
foreach ($folder in @($private, $output, $Work)) {
    if (([IO.Path]::GetFullPath($folder).TrimEnd('\') + '\').StartsWith($root, [StringComparison]::OrdinalIgnoreCase)) {
        throw 'Dossiers de signature et de construction hors du depot uniquement.'
    }
}
$secret = Join-Path $private 'recette.dpapi'
$store = Join-Path $private 'recette.p12'
$options = @()
if ($Salon) { $options += @('--salon', $Salon) }
if ($Initialize) {
    if ((Test-Path -LiteralPath $store) -or (Test-Path -LiteralPath (Join-Path $output 'jade-android.json'))) {
        throw 'Une signature existe deja. Conserver la cle et utiliser la mise a jour normale.'
    }
    New-Item -ItemType Directory -Path $private -Force | Out-Null
    if (!(Test-Path -LiteralPath $secret)) {
        $rng = [Security.Cryptography.RandomNumberGenerator]::Create()
        try {
            $bytes = [byte[]]::new(32)
            $rng.GetBytes($bytes)
            $key = ConvertTo-SecureString ([Convert]::ToBase64String($bytes)) -AsPlainText -Force
            [IO.File]::WriteAllText($secret, (ConvertFrom-SecureString $key))
        } finally {
            $rng.Dispose()
            [Array]::Clear($bytes, 0, $bytes.Length)
        }
    }
    $options += '--create-key'
}
$pass = ConvertTo-SecureString ([IO.File]::ReadAllText($secret))
$previous = $env:JADE_ANDROID_STOREPASS
try {
    $env:JADE_ANDROID_STOREPASS = [Net.NetworkCredential]::new('', $pass).Password
    & $Python (Join-Path $PSScriptRoot 'build.py') --sdk $Sdk --java-home $JavaHome --work $Work --keystore $store --publish $output @options
    if ($LASTEXITCODE) { throw 'Echec de la construction Android.' }
} finally {
    $env:JADE_ANDROID_STOREPASS = $previous
    $pass.Dispose()
}
