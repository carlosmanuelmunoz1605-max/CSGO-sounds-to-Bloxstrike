@echo off
title Equipar CT Driver Gloves (Model missing) - All Skins (by wear)
powershell -NoProfile -ExecutionPolicy Bypass -Command "$c = (Get-Content -LiteralPath '%~f0' | Select-Object -Skip 6) -join [Environment]::NewLine; Invoke-Expression $c"
pause
exit /b

$armaObjetivo = "Driver Gloves (Model missing)"
$skinObjetivo = "All Skins (by wear)"
$bandoObjetivo = "CT"
$jsonPath = "$env:LOCALAPPDATA\FleasionNT\configs\Bloxstrike.json"
if (-not (Test-Path $jsonPath)) { Write-Host "ERROR: No se encontro $jsonPath" -ForegroundColor Red; exit 1 }

$lines = [System.IO.File]::ReadAllLines($jsonPath)
$out = New-Object System.Collections.Generic.List[string] $lines.Length
$stack = New-Object System.Collections.Generic.List[string]
$modificados = 0

for ($i = 0; $i -lt $lines.Length; $i++) {
    $line = $lines[$i]
    if ($line.Contains('{')) {
        $grpName = ""
        for ($look = $i + 1; $look -le [Math]::Min($lines.Length - 1, $i + 4); $look++) {
            if ($lines[$look] -match '"name"\s*:\s*"([^"]+)"') { $grpName = $matches[1]; break }
            if ($lines[$look].Contains('{') -or $lines[$look].Contains('}')) { break }
        }
        $stack.Add($grpName)
    }

    if ($line.Contains('"enabled"') -and ($stack -match 'Gloves').Count -gt 0) {
        $tieneBando = ($stack -match "\b$bandoObjetivo\b").Count -gt 0
        $idxTipo = $stack.IndexOf($armaObjetivo)
        if ($tieneBando -and $idxTipo -ge 0 -and ($idxTipo + 1 -lt $stack.Count)) {
            $skNode = $stack[$idxTipo + 1]
            $val = if ($skNode -eq $skinObjetivo) { "true" } else { "false" }
            $line = $line -replace '"enabled"\s*:\s*(true|false)', "`"enabled`": $val"
            $modificados++
        }
    }

    if ($line.Contains('}') -and $stack.Count -gt 0) { $stack.RemoveAt($stack.Count - 1) }
    $out.Add($line)
}

if ($modificados -gt 0) {
    [System.IO.File]::WriteAllLines($jsonPath, $out, [System.Text.UTF8Encoding]::new($false))
    Write-Host "LISTO! Activado $bandoObjetivo $armaObjetivo | $skinObjetivo ($modificados reglas)." -ForegroundColor Green
} else {
    Write-Host "No se encontro '$armaObjetivo' en Gloves." -ForegroundColor Yellow
}