@echo off
title Equipar Butterfly Knife - Viridian 1 - 9 (Factory New)
powershell -NoProfile -ExecutionPolicy Bypass -Command "$code = (Get-Content -LiteralPath '%~f0' | Select-Object -Skip 6) -join [Environment]::NewLine; Invoke-Expression $code"
pause
exit /b

$armaObjetivo = "Butterfly Knife"
$skinObjetivo = "Viridian 1 - 9"
$bandoObjetivo = ""
$esCuchillo = "1"
$desgasteObjetivo = "Factory New"

$jsonPath = "$env:LOCALAPPDATA\FleasionNT\configs\Bloxstrike.json"
if (-not (Test-Path $jsonPath)) { Write-Host "ERROR: No se encontro $jsonPath" -ForegroundColor Red; exit 1 }

$userDir = [Environment]::GetFolderPath('UserProfile')
$dlDirs = @("$userDir\Downloads", "$userDir\OneDrive\Downloads") | Where-Object { Test-Path $_ }

$data = Get-Content -Path $jsonPath -Raw -Encoding UTF8 | ConvertFrom-Json
function Set-Prop($o, $p, $v) { Add-Member -InputObject $o -NotePropertyName $p -NotePropertyValue $v -Force }

function Arreglar-Obj($n) {
    if ($n.PSObject.Properties['local_path'] -and $n.local_path -match '\.obj$') {
        $fileName = [System.IO.Path]::GetFileName($n.local_path)
        foreach ($d in $dlDirs) {
            $cand = Join-Path $d $fileName
            if (Test-Path $cand) {
                Set-Prop $n 'local_path' $cand
                break
            }
        }
    }
    if ($n.PSObject.Properties['children']) {
        foreach ($h in $n.children) { Arreglar-Obj $h }
    }
}

function Activar-Arbol($n, $activar, $enSkinElegida) {
    $nom = if ($n.PSObject.Properties['name']) { $n.name } else { "" }
    $esWear = ($nom -match 'Factory New|Minimal Wear|Field-Tested|Well-Worn|Battle-Scarred')
    if ($esWear) {
        $esFN = ($nom -like "*$desgasteObjetivo*")
        Set-Prop $n 'enabled' ($activar -and $enSkinElegida -and $esFN)
    } else {
        Set-Prop $n 'enabled' ($activar -and $enSkinElegida)
    }
    if ($n.PSObject.Properties['children']) {
        foreach ($h in $n.children) { Activar-Arbol $h $activar $enSkinElegida }
    }
}

function Buscar-Arma($n, $bando="") {
    $nom = if ($n.PSObject.Properties['name']) { $n.name } else { "" }
    if ($nom -eq 'CT' -or $nom -match '\bCT\b') { $bando = "CT" }
    elseif ($nom -eq 'T' -or $nom -match '\bT\b') { $bando = "T" }

    if ($esCuchillo -eq "1" -and $nom -eq "$bandoObjetivo Knife (MODEL)" -and $n.PSObject.Properties['children']) {
        foreach ($m in $n.children) {
            if ($m.name -like "$bandoObjetivo Knife ->*") {
                $mName = $armaObjetivo -replace ' Knife$',''
                Set-Prop $m 'enabled' ($m.name -like "*$mName*")
            }
        }
    }

    $okBando = ($bandoObjetivo -eq "" -or $bando -eq $bandoObjetivo)
    if ($okBando -and ($nom -eq $armaObjetivo -or $nom -like "*$armaObjetivo*") -and $nom -notmatch '\(MODEL\)' -and $n.PSObject.Properties['children']) {
        Set-Prop $n 'enabled' $true
        foreach ($h in $n.children) {
            if ($h.name -eq "All Skins (by wear)" -and $h.PSObject.Properties['children']) {
                Set-Prop $h 'enabled' $true
                foreach ($skin in $h.children) {
                    $elegida = ($skin.name -like "*$skinObjetivo*")
                    Activar-Arbol $skin $true $elegida
                }
            } else {
                $elegida = ($h.name -like "*$skinObjetivo*")
                Activar-Arbol $h $true $elegida
            }
        }
        return $true
    }
    if ($n.PSObject.Properties['children']) {
        foreach ($h in $n.children) { if (Buscar-Arma $h $bando) { return $true } }
    }
    return $false
}

$ok = $false
foreach ($r in $data.replacement_rules) {
    Arreglar-Obj $r
    if (Buscar-Arma $r "") { $ok = $true }
}
if ($ok) {
    [System.IO.File]::WriteAllText($jsonPath, ($data | ConvertTo-Json -Depth 20), [System.Text.UTF8Encoding]::new($false))
    Write-Host "LISTO! Activado $bandoObjetivo $armaObjetivo | $skinObjetivo ($desgasteObjetivo) y rutas .obj actualizadas a Downloads." -ForegroundColor Green
} else {
    Write-Host "No se encontro '$armaObjetivo' en Bloxstrike.json" -ForegroundColor Yellow
}