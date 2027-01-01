@echo off
title Equipar CT Driver Gloves (Model missing) - Cardinal Weave (Factory New)
powershell -NoProfile -ExecutionPolicy Bypass -Command "$c = (Get-Content -LiteralPath '%~f0' | Select-Object -Skip 6) -join [Environment]::NewLine; Invoke-Expression $c"
pause
exit /b

$armaObjetivo = "Driver Gloves (Model missing)"
$skinObjetivo = "Cardinal Weave"
$bandoObjetivo = "CT"
$desgasteObjetivo = "Factory New"
$jsonPath = "$env:LOCALAPPDATA\FleasionNT\configs\Bloxstrike.json"
if (-not (Test-Path $jsonPath)) { Write-Host "ERROR: No se encontro $jsonPath" -ForegroundColor Red; exit 1 }

$lines = [System.IO.File]::ReadAllLines($jsonPath)
$out = New-Object System.Collections.Generic.List[string] $lines.Length
$stack = New-Object System.Collections.Generic.List[string]
$modificados = 0
$armaBase = ($armaObjetivo -replace '\s*\(.*?\)', '').Trim().ToLower().TrimEnd('s')

for ($i = 0; $i -lt $lines.Count; $i++) {
    $line = $lines[$i]
    if ($line.Contains('{')) {
        $grpName = ""
        for ($look = $i + 1; $look -le [Math]::Min($lines.Count - 1, $i + 4); $look++) {
            if ($lines[$look] -match '"name"\s*:\s*"([^"]+)"') { $grpName = $matches[1]; break }
            if ($lines[$look].Contains('{') -or $lines[$look].Contains('}')) { break }
        }
        $stack.Add($grpName)
    }

    if ($line.Contains('"enabled"') -and ($stack -contains "Gloves")) {
        $idxG = $stack.IndexOf("Gloves")
        if ($idxG + 1 -lt $stack.Count) {
            $bNode = $stack[$idxG + 1]
            if ($bNode -eq $bandoObjetivo -or $bNode -eq "$bandoObjetivo Gloves") {
                if ($idxG + 2 -ge $stack.Count) {
                    $line = $line -replace '"enabled"\s*:\s*(true|false)', '"enabled": true'
                    $modificados++
                } else {
                    $tNode = $stack[$idxG + 2]
                    $tBase = ($tNode -replace '\s*\(.*?\)', '').Trim().ToLower().TrimEnd('s')
                    $esT = ($tBase -eq $armaBase)

                    if (-not $esT) {
                        $line = $line -replace '"enabled"\s*:\s*(true|false)', '"enabled": false'
                        $modificados++
                    } elseif ($idxG + 3 -ge $stack.Count) {
                        $line = $line -replace '"enabled"\s*:\s*(true|false)', '"enabled": true'
                        $modificados++
                    } else {
                        $sub1 = $stack[$idxG + 3]
                        if ($sub1 -match 'Whiteout|Default') {
                            $line = $line -replace '"enabled"\s*:\s*(true|false)', '"enabled": false'
                            $modificados++
                        } elseif ($sub1 -match 'Left ->|Right ->') {
                            $line = $line -replace '"enabled"\s*:\s*(true|false)', '"enabled": true'
                            $modificados++
                        } else {
                            $offsetSk = if ($sub1 -match 'All Skins') { 4 } else { 3 }
                            if ($idxG + $offsetSk -lt $stack.Count) {
                                $skNode = $stack[$idxG + $offsetSk]
                                $esSk = ($skNode.IndexOf($skinObjetivo, [System.StringComparison]::OrdinalIgnoreCase) -ge 0)
                                $wearNode = if ($idxG + $offsetSk + 1 -lt $stack.Count) { $stack[$idxG + $offsetSk + 1] } else { "" }
                                $esFN = ($wearNode -eq "" -or $wearNode.IndexOf($desgasteObjetivo, [System.StringComparison]::OrdinalIgnoreCase) -ge 0)
                                $val = if ($esSk -and $esFN) { "true" } else { "false" }
                                $line = $line -replace '"enabled"\s*:\s*(true|false)', "`"enabled`": $val"
                                $modificados++
                            } else {
                                $line = $line -replace '"enabled"\s*:\s*(true|false)', '"enabled": true'
                                $modificados++
                            }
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
    Write-Host "LISTO! Activado $bandoObjetivo -> $armaObjetivo | $skinObjetivo ($desgasteObjetivo) ($modificados reglas)." -ForegroundColor Green
} else {
    Write-Host "No se encontro '$armaObjetivo' en Gloves ($bandoObjetivo)." -ForegroundColor Yellow
}