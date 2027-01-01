@echo off
title Equipar CT Driver Gloves - Midnight Weave (Factory New)
powershell -NoProfile -ExecutionPolicy Bypass -Command "$c = (Get-Content -LiteralPath '%~f0' | Select-Object -Skip 6) -join [Environment]::NewLine; Invoke-Expression $c"
pause
exit /b

$armaObjetivo = "Driver Gloves (Model missing)"
$skinObjetivo = "Midnight Weave"
$bandoObjetivo = "CT"
$desgasteObjetivo = "Factory New"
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
        $idxGloves = $stack.IndexOf("Gloves")
        if ($idxGloves + 1 -lt $stack.Count -and $stack[$idxGloves + 1] -match "\b$bandoObjetivo\b") {
            if ($idxGloves + 2 -lt $stack.Count) {
                $tipoNode = $stack[$idxGloves + 2]
                $esTipoElegido = ($tipoNode -eq $armaObjetivo -or $tipoNode.Contains($armaObjetivo))

                if (-not $esTipoElegido) {
                    $line = $line -replace '"enabled"\s*:\s*(true|false)', '"enabled": false'
                    $modificados++
                }
                else {
                    if ($idxGloves + 3 -ge $stack.Count) {
                        $line = $line -replace '"enabled"\s*:\s*(true|false)', '"enabled": true'
                        $modificados++
                    }
                    else {
                        $sub1 = $stack[$idxGloves + 3]
                        if ($sub1 -ne "All Skins (by wear)") {
                            $line = $line -replace '"enabled"\s*:\s*(true|false)', '"enabled": true'
                            $modificados++
                        }
                        elseif ($idxGloves + 4 -lt $stack.Count) {
                            $skNode = $stack[$idxGloves + 4]
                            $esSk = ($skNode.IndexOf($skinObjetivo, [System.StringComparison]::OrdinalIgnoreCase) -ge 0)
                            $wearNode = if ($idxGloves + 5 -lt $stack.Count) { $stack[$idxGloves + 5] } else { "" }

                            if ($wearNode -eq "") {
                                $val = if ($esSk) { "true" } else { "false" }
                            } else {
                                $esFN = ($wearNode.IndexOf($desgasteObjetivo, [System.StringComparison]::OrdinalIgnoreCase) -ge 0)
                                $val = if ($esSk -and $esFN) { "true" } else { "false" }
                            }
                            $line = $line -replace '"enabled"\s*:\s*(true|false)', "`"enabled`": $val"
                            $modificados++
                        }
                    }
                }
            }
        }
    }

    if ($line.Contains('}') -and $stack.Count -gt 0) { $stack.RemoveAt($stack.Count - 1) }
    $out.Add($line)
}

if ($modificados -gt 0) {
    [System.IO.File]::WriteAllLines($jsonPath, $out, [System.Text.UTF8Encoding]::new($false))
    Write-Host "LISTO! Activado $bandoObjetivo $armaObjetivo | $skinObjetivo ($desgasteObjetivo) ($modificados reglas)." -ForegroundColor Green
} else {
    Write-Host "No se encontro '$armaObjetivo' en Gloves ($bandoObjetivo)." -ForegroundColor Yellow
}