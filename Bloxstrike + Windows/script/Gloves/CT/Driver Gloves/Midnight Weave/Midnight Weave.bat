@echo off
title Equipar CT Driver Gloves (Model missing) - Midnight Weave
powershell -NoProfile -ExecutionPolicy Bypass -Command "$c = (Get-Content -LiteralPath '%~f0' | Select-Object -Skip 6) -join [Environment]::NewLine; Invoke-Expression $c"
pause
exit /b

$armaObjetivo = "Driver Gloves (Model missing)"
$skinObjetivo = "Midnight Weave"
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

    if ($line.Contains('"enabled"') -and ($stack -contains "Gloves")) {
        $idxG = $stack.IndexOf("Gloves")
        if ($idxG + 1 -lt $stack.Count -and $stack[$idxG + 1] -match "\b$bandoObjetivo\b" -and $idxG + 2 -lt $stack.Count) {
            $tNode = $stack[$idxG + 2]
            $esT = ($tNode -eq $armaObjetivo -or $tNode.Contains($armaObjetivo))
            if (-not $esT) {
                $line = $line -replace '"enabled"\s*:\s*(true|false)', '"enabled": false'
                $modificados++
            } elseif ($idxG + 3 -ge $stack.Count) {
                $line = $line -replace '"enabled"\s*:\s*(true|false)', '"enabled": true'
                $modificados++
            } else {
                $sub1 = $stack[$idxG + 3]
                if ($sub1 -notmatch 'All Skins') {
                    $line = $line -replace '"enabled"\s*:\s*(true|false)', '"enabled": true'
                    $modificados++
                } elseif ($idxG + 4 -lt $stack.Count) {
                    $skNode = $stack[$idxG + 4]
                    $val = if ($skNode.IndexOf($skinObjetivo, [System.StringComparison]::OrdinalIgnoreCase) -ge 0) { "true" } else { "false" }
                    $line = $line -replace '"enabled"\s*:\s*(true|false)', "`"enabled`": $val"
                    $modificados++
                }
            }
        }
    }

    if ($line.Contains('}') -and $stack.Count -gt 0) { $stack.RemoveAt($stack.Count - 1) }
    $out.Add($line)
}

if ($modificados -gt 0) {
    [System.IO.File]::WriteAllLines($jsonPath, $out, [System.Text.UTF8Encoding]::new($false))
    Write-Host "LISTO! Activado $bandoObjetivo $armaObjetivo | $skinObjetivo ($modificados reglas)." -ForegroundColor Green
} else {
    Write-Host "No se encontro '$armaObjetivo' en Gloves ($bandoObjetivo)." -ForegroundColor Yellow
}