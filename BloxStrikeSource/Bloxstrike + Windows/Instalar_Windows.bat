@echo off
title Instalador Bloxstrike + CSGO Sounds (Windows)
powershell -NoProfile -ExecutionPolicy Bypass -Command "$batDir = '%~dp0'.TrimEnd('\'); $c = (Get-Content -LiteralPath '%~f0' | Select-Object -Skip 6) -join [Environment]::NewLine; Invoke-Expression $c"
pause
exit /b

$ErrorActionPreference = 'Stop'
Write-Host "Iniciando instalador para Windows..." -ForegroundColor Cyan

$cfg = "$env:LOCALAPPDATA\FleasionNT\configs"
if (-not (Test-Path $cfg)) {
    Write-Host "Creando carpeta $cfg..." -ForegroundColor Yellow
    New-Item -ItemType Directory -Path $cfg -Force | Out-Null
}

$wSrc = Join-Path $batDir "weapons"
$wZip = Join-Path $batDir "weapons.zip"
if (-not (Test-Path $wSrc) -and (Test-Path $wZip)) {
    Write-Host "Extrayendo weapons.zip..." -ForegroundColor Yellow
    Expand-Archive -Path $wZip -DestinationPath $batDir -Force
}
if (-not (Test-Path $wSrc)) {
    Write-Host "ERROR: No se encontro la carpeta 'weapons' junto al instalador." -ForegroundColor Red
    exit 1
}

Write-Host "Copiando sonidos de armas a FleasionNT..." -ForegroundColor Yellow
$wDst = Join-Path $cfg "weapons"
if (Test-Path $wDst) { Remove-Item $wDst -Recurse -Force }
Copy-Item -Path $wSrc -Destination $wDst -Recurse -Force

$srcJson = Get-ChildItem -Path $batDir -Filter "*.json" | Select-Object -First 1
if (-not $srcJson) {
    Write-Host "ERROR: No se encontro ningun archivo .json base en la carpeta." -ForegroundColor Red
    exit 1
}

Write-Host "Vinculando sonidos en $($srcJson.Name)..." -ForegroundColor Cyan

$armas = [ordered]@{
    'butterfly knife'='knife_flick'; 'skeleton knife'='knife_ursus'; 'stiletto knife'='knife_stilleto';
    'desert eagle'='deagle'; 'dual berettas'='elite'; 'r8 revolver'='revolver';
    'flip knife'='knife_flip'; 'gut knife'='knife_bowie'; 'm9 bayonet'='knife';
    'five-seven'='fiveseven'; 'he grenade'='hegrenade'; 'incendiary'='incgrenade';
    'sawed-off'='sawedoff'; 'flashbang'='flashbang'; 'pp-bizon'='bizon';
    'ct knife'='knife'; 'karambit'='knife'; 't knife'='knife'; 'molotov'='molotov';
    'scar-20'='scar20'; 'sg 553'='sg556'; 'ssg 08'='ssg08'; 'ump-45'='ump45';
    'xm1014'='xm1014'; 'ak-47'='ak47'; 'deagle'='deagle'; 'famas'='famas';
    'galil'='galilar'; 'glock'='glock18'; 'mac-10'='mac10'; 'mag-7'='mag7';
    'negev'='negev'; 'p2000'='hkp2000'; 'smoke'='smokegrenade'; 'tec-9'='tec9';
    'ak47'='ak47'; 'bizon'='bizon'; 'cz75'='cz75a'; 'decoy'='decoy';
    'flash'='flashbang'; 'g3sg1'='g3sg1'; 'm4a1'='m4a1'; 'm4a4'='m4a1';
    'm249'='m249'; 'nova'='nova'; 'p250'='p250'; 'zeus'='taser';
    'aug'='aug'; 'awp'='awp'; 'bomb'='c4'; 'frag'='hegrenade';
    'mp5'='mp5'; 'mp7'='mp7'; 'mp9'='mp9'; 'p90'='p90'; 'usp'='usp'; 'c4'='c4'
}

$acciones = @(
    @('mag in right', @('rightclipin','clipin')), @('mag in left', @('leftclipin','clipin')),
    @('shoot', @('taser','_01.','-1.')), @('fire', @('_01.','-1.','fire','burn','ignite')),
    @('mag out', @('clipout')), @('mag in', @('clipin','addammo')),
    @('bolt forward', @('boltforward','boltrelease','slideforward')),
    @('bolt release', @('boltforward','boltrelease','slideforward')),
    @('bolt back', @('boltback','boltpull','slideback')),
    @('bolt pull', @('boltback','boltpull','slideback')),
    @('pull back', @('boltback','boltpull','slideback')),
    @('bolt', @('boltback','boltpull','boltforward','slide')),
    @('equip', @('draw','deploy')), @('draw', @('draw','deploy')),
    @('flip', @('twirl','flip','lookat','inspect','draw')),
    @('inspect', @('lookat','inspect','twirl')),
    @('handling', @('handling','lookat','inspect','draw')),
    @('tap', @('hit','cliphit','clipin')), @('pump', @('pump')),
    @('insert', @('insertshell','insert')), @('chain', @('chain')),
    @('cover up', @('coverup')), @('cover down', @('coverdown')),
    @('prepare', @('prepare','hammer','draw')),
    @('side release', @('siderelease','clipout')), @('side in', @('sidein','clipin','draw')),
    @('hammer', @('hammer','prepare')), @('screw on1', @('screw_1')),
    @('screw on2', @('screw_2')), @('screw on3', @('screw_3')),
    @('screw on4', @('screw_4')), @('screw on5', @('screw_5')),
    @('screw on end', @('screw_on_start','screw_off_end')),
    @('silencer', @('silencer_01','silencer_on')),
    @('start', @('pinpull','pullpin','draw')), @('clip', @('pinpull','pullpin','draw')),
    @('throw', @('throw')), @('bounce', @('bounce','hit')),
    @('boom', @('explode')), @('explosion', @('explode')),
    @('flashed', @('explode')), @('flash', @('explode')),
    @('plant', @('plant')), @('defus', @('disarm','defuse')), @('beep', @('beep')),
    @('hit one', @('hit1','hit_01','slash1','slash')),
    @('hit two', @('hit2','hit_02','slash2','slash')),
    @('hit three', @('hit3','hit_03','hit1','slash')),
    @('back stab', @('stab')), @('zoom out', @('zoom_out')), @('zoom', @('zoom_in','zoom'))
)

$cacheAudios = @{}
function Buscar-Local($carpeta, $pistas) {
    $ruta = Join-Path $wDst $carpeta
    if (-not (Test-Path $ruta)) { return $null }
    if (-not $cacheAudios.ContainsKey($carpeta)) {
        $cacheAudios[$carpeta] = Get-ChildItem -Path $ruta | Where-Object { $_.Extension -in '.mp3','.ogg','.wav' } | Sort-Object Name
    }
    foreach ($p in $pistas) {
        foreach ($f in $cacheAudios[$carpeta]) {
            if ($f.Name.ToLower().Contains($p)) { return (Join-Path $ruta $f.Name) }
        }
    }
    return $null
}

$lines = [System.IO.File]::ReadAllLines($srcJson.FullName)
$out = New-Object System.Collections.Generic.List[string] $lines.Length
$stack = New-Object System.Collections.Generic.List[string]
$totalSonidos = 0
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
        $nlStack = $stack | ForEach-Object { $_.ToLower() }
        $enAnim = ($nlStack -match 'anim').Count -gt 0
        $enSkins = ($nlStack -contains 'skins')

        if (-not $enAnim -and -not $enSkins) {
            $arma = $null
            for ($k = $nlStack.Count - 1; $k -ge 0; $k--) {
                foreach ($key in $armas.Keys) {
                    if ($nlStack[$k].Contains($key)) { $arma = $armas[$key]; break }
                }
                if ($arma) { break }
            }

            if ($arma) {
                $nodoNombre = $nlStack[$nlStack.Count - 1]
                $rutaAudio = $null
                foreach ($acc in $acciones) {
                    if ($nodoNombre.Contains($acc[0])) {
                        $rutaAudio = Buscar-Local $arma $acc[1]
                        break
                    }
                }

                if ($rutaAudio) {
                    $escPath = $rutaAudio.Replace('\', '\\')
                    $out.Add(($line -replace '"mode"\s*:\s*"[^"]+"', '"mode": "local"'))
                    $i++
                    while ($i -lt $lines.Count) {
                        $subL = $lines[$i]
                        if ($subL -match '"(with_id|cdn_url|local_path)"') {
                            if ($subL.TrimEnd().EndsWith(',')) {
                                $out.Add("`"local_path`": `"$escPath`",")
                            } else {
                                $out.Add("`"local_path`": `"$escPath`"")
                            }
                            $totalSonidos++
                        } elseif ($subL -match '"enabled"\s*:\s*(true|false)') {
                            $out.Add(($subL -replace '"enabled"\s*:\s*(true|false)', '"enabled": true'))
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
    }

    if ($line.Contains('}') -and $stack.Count -gt 0) { $stack.RemoveAt($stack.Count - 1) }
    $out.Add($line)
    $i++
}

$outFile = Join-Path $cfg "Bloxstrike.json"
[System.IO.File]::WriteAllLines($outFile, $out, [System.Text.UTF8Encoding]::new($false))
Write-Host "INSTALACION COMPLETA! Se vincularon $totalSonidos sonidos en: $outFile" -ForegroundColor Green
