@echo off
title Instalador Automatico de Modelos 3D (.obj) - Bloxstrike
powershell -NoProfile -ExecutionPolicy Bypass -Command "$batDir = '%~dp0'.TrimEnd('\'); $c = (Get-Content -LiteralPath '%~f0' | Select-Object -Skip 6) -join [Environment]::NewLine; Invoke-Expression $c"
pause
exit /b

$jsonPath = "$env:LOCALAPPDATA\FleasionNT\configs\Bloxstrike.json"
if (-not (Test-Path $jsonPath)) { Write-Host "ERROR: No se encontro $jsonPath" -ForegroundColor Red; exit 1 }

# Carpeta padre (script\obj) donde estan todos los archivos .obj
$objFolder = Split-Path -Parent $batDir

$lines = [System.IO.File]::ReadAllLines($jsonPath)
$out = New-Object System.Collections.Generic.List[string] $lines.Length
$actualizados = 0

for ($i = 0; $i -lt $lines.Length; $i++) {
    $line = $lines[$i]
    if ($line.Contains('"local_path"') -and $line -match '"local_path"\s*:\s*"([^"]+\.obj)"') {
        $fn = [System.IO.Path]::GetFileName($matches[1].Replace('\\', '\'))
        $cand = Join-Path $objFolder $fn
        if (Test-Path $cand) {
            $esc = $cand.Replace('\', '\\')
            $line = $line -replace '"local_path"\s*:\s*"[^"]+"', "`"local_path`": `"$esc`""
            $actualizados++
        }
    }
    $out.Add($line)
}

if ($actualizados -gt 0) {
    [System.IO.File]::WriteAllLines($jsonPath, $out, [System.Text.UTF8Encoding]::new($false))
    Write-Host "LISTO! Se actualizaron $actualizados rutas de archivos .obj (cuchillos y guantes) hacia: $objFolder" -ForegroundColor Green
} else {
    Write-Host "AVISO: No se encontraron archivos .obj coincidentes dentro de $objFolder" -ForegroundColor Yellow
}