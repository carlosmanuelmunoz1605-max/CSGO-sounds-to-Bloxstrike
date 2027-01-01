@echo off
title Equipar T T Default Gloves - Skin 2
powershell -NoProfile -ExecutionPolicy Bypass -Command "$c = (Get-Content -LiteralPath '%~f0' | Select-Object -Skip 6) -join [Environment]::NewLine; Invoke-Expression $c"
pause
exit /b

$armaObjetivo = "T Default Gloves"
$skinObjetivo = "Skin 2"
$bandoObjetivo = "T"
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

    if ($line.Contains('"enabled"') -and $stack.Contains("Skins") -and $stack.Contains("Gloves") -and $stack.Contains($bandoObjetivo)) {
        $idxTipo = -1
        for ($k = 0; $k -lt $stack.Count; $k++) {
            if ($stack[$k].IndexOf($armaObjetivo, [System.StringComparison]::OrdinalIgnoreCase) -ge 0) { $idxTipo = $k; break }
        }
        if ($idxTipo -ge 0 -and ($idxTipo + 1 -lt $stack.Count)) {
            $skNode = $stack[$idxTipo + 1]
            $val = if ($skNode.IndexOf($skinObjetivo, [System.StringComparison]::OrdinalIgnoreCase) -ge 0) { "true" } else { "false" }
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
    Write-Host "No se encontro '$armaObjetivo' en Skins > Gloves." -ForegroundColor Yellow
}