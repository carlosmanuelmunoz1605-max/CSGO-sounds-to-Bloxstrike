@echo off
title Instalador Automatico de Modelos 3D (.obj) - Bloxstrike
powershell -NoProfile -ExecutionPolicy Bypass -Command "$batDir = '%~dp0'.TrimEnd('\'); $c = (Get-Content -LiteralPath '%~f0' | Select-Object -Skip 6) -join [Environment]::NewLine; Invoke-Expression $c"
pause
exit /b

$jsonPath = "$env:LOCALAPPDATA\FleasionNT\configs\Bloxstrike.json"
if (-not (Test-Path $jsonPath)) { Write-Host "ERROR: No se encontro $jsonPath" -ForegroundColor Red; exit 1 }

$objFolder = Split-Path -Parent $batDir
$lines = [System.IO.File]::ReadAllLines($jsonPath)
$out = New-Object System.Collections.Generic.List[string] $lines.Length
$stack = New-Object System.Collections.Generic.List[string]
$actualizados = 0
$i = 0

while ($i -lt $lines.Count) {
    $line = $lines[$i]
    if ($line.Contains('{')) {
        $grpName = ""
        for ($look = $i + 1; $look -le [Math]::Min($lines.Count - 1, $i + 4); $look++) {
            if ($lines[$look] -match '"name"\s*:\s*"([^"]+)"') { $grpName = $matches[1]; break }
            if ($lines[$look].Contains('{') -or $lines[$look].Contains('}')) { break }
        }
        $stack.Add($grpName)
    }

    if ($line -match '"mode"\s*:\s*"(id|cdn|local)"' -and $stack.Count -gt 0) {
        $nodoNom = $stack[$stack.Count - 1].ToLower()
        $targetObj = $null

        if ($stack.Contains("CT Knife (MODEL)") -and $nodoNom.Contains("karambit")) { $targetObj = "karambit_ct.obj" }
        elseif ($stack.Contains("T Knife (MODEL)") -and $nodoNom.Contains("karambit")) { $targetObj = "karambit_t.obj" }
        elseif ($stack.Contains("CT Gloves") -or $stack.Contains("T Gloves")) {
            $lado = if ($nodoNom.Contains("left")) { "left" } elseif ($nodoNom.Contains("right")) { "right" } else { "" }
            if ($lado -ne "") {
                if ($nodoNom.Contains("driver")) { $targetObj = "driver_${lado}_fit.obj" }
                elseif ($nodoNom.Contains("wrap")) { $targetObj = "wraps_${lado}_fit.obj" }
                elseif ($nodoNom.Contains("operator")) { $targetObj = "operator_${lado}_fit.obj" }
                elseif ($nodoNom.Contains("sport")) { $targetObj = "sport_${lado}_original.obj" }
            }
        }

        if ($targetObj) {
            $cand = Join-Path $objFolder $targetObj
            if (Test-Path $cand) {
                $esc = $cand.Replace('\', '\\')
                $out.Add(($line -replace '"mode"\s*:\s*"[^"]+"', '"mode": "local"'))
                $i++
                $wrotePath = $false
                while ($i -lt $lines.Count) {
                    $subL = $lines[$i]
                    if ($subL -match '"(with_id|cdn_url|local_path)"') {
                        if (-not $wrotePath) {
                            $comma = if ($subL.TrimEnd().EndsWith(',')) { "," } else { "" }
                            $out.Add("`"local_path`": `"$esc`"$comma")
                            $wrotePath = $true
                            $actualizados++
                        }
                    } else {
                        $out.Add($subL)
                    }
                    if ($subL.Contains('}')) {
                        if ($stack.Count -gt 0) { $stack.RemoveAt($stack.Count - 1) }
                        break
                    }
                    $i++
                }
                $i++
                continue
            }
        }
    }

    if ($line.Contains('}') -and $stack.Count -gt 0) { $stack.RemoveAt($stack.Count - 1) }
    $out.Add($line)
    $i++
}

if ($actualizados -gt 0) {
    [System.IO.File]::WriteAllLines($jsonPath, $out, [System.Text.UTF8Encoding]::new($false))
    Write-Host "LISTO! Se configuraron $actualizados modelos 3D (.obj) en modo Local desde: $objFolder" -ForegroundColor Green
} else {
    Write-Host "AVISO: No se encontraron archivos .obj en $objFolder" -ForegroundColor Yellow
}