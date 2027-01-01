@echo off
title Equipar Butterfly Knife - Viridian 1 - 9 (Factory New)
powershell -NoProfile -ExecutionPolicy Bypass -Command "$c = (Get-Content -LiteralPath '%~f0' | Select-Object -Skip 6) -join [Environment]::NewLine; Invoke-Expression $c"
pause
exit /b

$armaObjetivo = "Butterfly Knife"
$skinObjetivo = "Viridian 1 - 9"
$bandoObjetivo = ""
$esCuchillo = "1"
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

    if ($line.Contains('"enabled"') -and $stack.Count -gt 0) {
        $esSonido = $false
        for ($w = [Math]::Max(0, $i - 3); $w -le [Math]::Min($lines.Length - 1, $i + 2); $w++) {
            if ($lines[$w] -match '\.(wav|mp3|ogg)"') { $esSonido = $true; break }
        }

        if (-not $esSonido) {
            $enModelo = $false
            $tieneBando = ($bandoObjetivo -eq "")
            $idxArma = -1

            for ($k = 0; $k -lt $stack.Count; $k++) {
                $item = $stack[$k]
                if ($item.Contains('(MODEL)')) { $enModelo = $true }
                if ($item -eq $bandoObjetivo -or $item -match "\b$bandoObjetivo\b") { $tieneBando = $true }
                if ($idxArma -lt 0 -and ($item -eq $armaObjetivo -or $item.Contains($armaObjetivo)) -and -not $item.Contains('(MODEL)')) { $idxArma = $k }
            }

            if ($enModelo -and $esCuchillo -eq "1" -and $stack.Contains("$bandoObjetivo Knife (MODEL)")) {
                $nodoActual = $stack[$stack.Count - 1]
                if ($nodoActual.StartsWith("$bandoObjetivo Knife ->")) {
                    $mName = $armaObjetivo -replace ' Knife$',''
                    $val = if ($nodoActual.Contains($mName)) { "true" } else { "false" }
                    $line = $line -replace '"enabled"\s*:\s*(true|false)', "`"enabled`": $val"
                }
            }
            elseif (-not $enModelo -and $tieneBando -and $idxArma -ge 0 -and ($idxArma -lt $stack.Count - 1)) {
                $skinNode = ""; $wearNode = ""
                for ($k = $idxArma + 1; $k -lt $stack.Count; $k++) {
                    $sub = $stack[$k]
                    if ($sub -ne "" -and $sub -ne "All Skins (by wear)" -and $sub -ne "Skin Name (template)") {
                        if ($skinNode -eq "") { $skinNode = $sub }
                        if ($sub -match 'Factory New|Minimal Wear|Field-Tested|Well-Worn|Battle-Scarred') { $wearNode = $sub }
                    }
                }

                if ($skinNode -ne "") {
                    $esSkinElegida = ($skinNode.IndexOf($skinObjetivo, [System.StringComparison]::OrdinalIgnoreCase) -ge 0)
                    $nodoActual = $stack[$stack.Count - 1]

                    if ($nodoActual -eq $skinNode -and $wearNode -eq "") {
                        $nuevoEstado = if ($esSkinElegida) { "true" } else { "false" }
                    }
                    elseif ($wearNode -ne "") {
                        $esFN = ($wearNode.IndexOf($desgasteObjetivo, [System.StringComparison]::OrdinalIgnoreCase) -ge 0)
                        $nuevoEstado = if ($esSkinElegida -and $esFN) { "true" } else { "false" }
                    }
                    else {
                        $nuevoEstado = if ($esSkinElegida) { "true" } else { "false" }
                    }

                    $line = $line -replace '"enabled"\s*:\s*(true|false)', "`"enabled`": $nuevoEstado"
                    $modificados++
                }
            }
        }
    }

    if ($line.Contains('}') -and $stack.Count -gt 0) {
        $stack.RemoveAt($stack.Count - 1)
    }
    $out.Add($line)
}

if ($modificados -gt 0) {
    [System.IO.File]::WriteAllLines($jsonPath, $out, [System.Text.UTF8Encoding]::new($false))
    Write-Host "LISTO! Activado $bandoObjetivo $armaObjetivo | $skinObjetivo ($desgasteObjetivo) ($modificados reglas)." -ForegroundColor Green
} else {
    Write-Host "No se encontro '$armaObjetivo' en Bloxstrike.json" -ForegroundColor Yellow
}