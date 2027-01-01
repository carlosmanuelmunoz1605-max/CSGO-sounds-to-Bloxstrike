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

$lines = Get-Content -Path $jsonPath -Encoding UTF8
$depth = 0
$stack = New-Object System.Collections.Generic.List[object]
$lastName = ""
$modificados = 0

for ($i = 0; $i -lt $lines.Count; $i++) {
    $line = $lines[$i]
    if ($line -match '"name"\s*:\s*"([^"]+)"') {
        $lastName = $matches[1]
    }
    if ($line -match '\{') {
        $depth++
        $stack.Add([PSCustomObject]@{ Depth = $depth; Name = $lastName })
        $lastName = ""
    }

    # Evalua el contexto actual en la pila de carpetas
    $nombres = $stack | ForEach-Object { $_.Name }
    $enModelo = ($nombres -match '\(MODEL\)').Count -gt 0

    if ($enModelo -and $esCuchillo -eq "1" -and ($nombres -contains "$bandoObjetivo Knife (MODEL)")) {
        $nodoActual = $stack[$stack.Count - 1].Name
        if ($nodoActual -like "$bandoObjetivo Knife ->*" -and $line -match '"enabled"\s*:\s*(true|false)') {
            $mName = $armaObjetivo -replace ' Knife$',''
            $val = if ($nodoActual -like "*$mName*") { "true" } else { "false" }
            $lines[$i] = $line -replace '"enabled"\s*:\s*(true|false)', "`"enabled`": $val"
        }
    }
    elseif (-not $enModelo) {
        $coincideBando = ($bandoObjetivo -eq "" -or ($nombres -contains $bandoObjetivo))
        $idxArma = -1
        for ($k = 0; $k -lt $nombres.Count; $k++) {
            if ($nombres[$k] -eq $armaObjetivo -or $nombres[$k] -like "*$armaObjetivo*") { $idxArma = $k; break }
        }

        if ($coincideBando -and $idxArma -ge 0 -and $line -match '"enabled"\s*:\s*(true|false)') {
            # Hijos por debajo de la carpeta del arma
            $subNombres = if ($idxArma + 1 -lt $nombres.Count) { $nombres[($idxArma + 1)..($nombres.Count - 1)] } else { @() }
            $subNombres = $subNombres | Where-Object { $_ -ne "" -and $_ -ne "All Skins (by wear)" }

            if ($subNombres.Count -gt 0) {
                $skinNode = $subNombres[0]
                $esSkinElegida = ($skinNode -like "*$skinObjetivo*")
                $tieneWear = ($subNombres -match 'Factory New|Minimal Wear|Field-Tested|Well-Worn|Battle-Scarred').Count -gt 0
                $esFN = ($subNombres -match [regex]::Escape($desgasteObjetivo)).Count -gt 0

                if ($tieneWear) {
                    $nuevoEstado = if ($esSkinElegida -and $esFN) { "true" } else { "false" }
                } else {
                    $nuevoEstado = if ($esSkinElegida) { "true" } else { "false" }
                }
                $lines[$i] = $line -replace '"enabled"\s*:\s*(true|false)', "`"enabled`": $nuevoEstado"
                $modificados++
            }
        }
    }

    if ($line -match '\}') {
        if ($stack.Count -gt 0) { $stack.RemoveAt($stack.Count - 1) }
        $depth--
    }
}

if ($modificados -gt 0) {
    [System.IO.File]::WriteAllLines($jsonPath, $lines, [System.Text.UTF8Encoding]::new($false))
    Write-Host "LISTO! Activado $bandoObjetivo $armaObjetivo | $skinObjetivo ($desgasteObjetivo) ($modificados reglas actualizadas)." -ForegroundColor Green
} else {
    Write-Host "No se encontro '$armaObjetivo' en Bloxstrike.json" -ForegroundColor Yellow
}