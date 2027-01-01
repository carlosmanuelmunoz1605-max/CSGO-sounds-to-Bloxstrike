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

Add-Type -AssemblyName System.Web.Extensions
$ser = New-Object System.Web.Script.Serialization.JavaScriptSerializer
$ser.MaxJsonLength = [int]::MaxValue
$data = $ser.DeserializeObject((Get-Content -Path $jsonPath -Raw -Encoding UTF8))

function Activar-Arbol($n, $activar, $enSkinElegida) {
    $nom = if ($n.ContainsKey('name')) { $n['name'] } else { "" }
    $esWear = ($nom -match 'Factory New|Minimal Wear|Field-Tested|Well-Worn|Battle-Scarred')
    if ($esWear) {
        $esFN = ($nom -like "*$desgasteObjetivo*")
        $n['enabled'] = [bool]($activar -and $enSkinElegida -and $esFN)
    } else {
        $n['enabled'] = [bool]($activar -and $enSkinElegida)
    }
    if ($n.ContainsKey('children')) {
        foreach ($h in $n['children']) { Activar-Arbol $h $activar $enSkinElegida }
    }
}

function Buscar-Arma($n, $bando="") {
    $nom = if ($n.ContainsKey('name')) { $n['name'] } else { "" }
    if ($nom -eq 'CT' -or $nom -match '\bCT\b') { $bando = "CT" }
    elseif ($nom -eq 'T' -or $nom -match '\bT\b') { $bando = "T" }

    if ($esCuchillo -eq "1" -and $nom -eq "$bandoObjetivo Knife (MODEL)" -and $n.ContainsKey('children')) {
        foreach ($m in $n['children']) {
            if ($m['name'] -like "$bandoObjetivo Knife ->*") {
                $mName = $armaObjetivo -replace ' Knife$',''
                $m['enabled'] = [bool]($m['name'] -like "*$mName*")
            }
        }
    }

    $okBando = ($bandoObjetivo -eq "" -or $bando -eq $bandoObjetivo)
    if ($okBando -and ($nom -eq $armaObjetivo -or $nom -like "*$armaObjetivo*") -and $nom -notmatch '\(MODEL\)' -and $n.ContainsKey('children')) {
        $n['enabled'] = $true
        foreach ($h in $n['children']) {
            if ($h['name'] -eq "All Skins (by wear)" -and $h.ContainsKey('children')) {
                $h['enabled'] = $true
                foreach ($skin in $h['children']) {
                    $elegida = ($skin['name'] -like "*$skinObjetivo*")
                    Activar-Arbol $skin $true $elegida
                }
            } else {
                $elegida = ($h['name'] -like "*$skinObjetivo*")
                Activar-Arbol $h $true $elegida
            }
        }
        return $true
    }
    if ($n.ContainsKey('children')) {
        foreach ($h in $n['children']) { if (Buscar-Arma $h $bando) { return $true } }
    }
    return $false
}

$ok = $false
foreach ($r in $data['replacement_rules']) { if (Buscar-Arma $r "") { $ok = $true } }
if ($ok) {
    [System.IO.File]::WriteAllText($jsonPath, $ser.Serialize($data), [System.Text.UTF8Encoding]::new($false))
    Write-Host "LISTO! Activado $bandoObjetivo $armaObjetivo | $skinObjetivo ($desgasteObjetivo)." -ForegroundColor Green
} else {
    Write-Host "No se encontro '$armaObjetivo' en Bloxstrike.json" -ForegroundColor Yellow
}