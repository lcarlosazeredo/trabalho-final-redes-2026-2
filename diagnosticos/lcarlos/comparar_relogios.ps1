# Execute no PowerShell, na pasta em que deseja salvar a coleta.
# Mede o intervalo entre amostras recebidas. A entrega das linhas tem latencia.
# As colunas windows_100ns e utc_100ns estao em unidades de 100 ns.
$py = @'
import time
start=time.monotonic()
for i in range(101):
    time.sleep(max(0,start+i-time.monotonic()))
    print(i, time.monotonic_ns(), time.time_ns(),time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW),flush=True)
'@
$sw=[System.Diagnostics.Stopwatch]::StartNew()
$rows = wsl.exe -d Ubuntu --exec /usr/bin/python3 -u -c $py | ForEach-Object {
    $elapsed=$sw.Elapsed.Ticks
    $utc=[DateTime]::UtcNow.Ticks
    if ($_ -match '^\d+ \d+ \d+ \d+$'){ "$_ $elapsed $utc" } else {Write-Host $_}
}
if ($rows.Count -ne 101) {throw "Amostras: $($rows.Count)"}
$file=Join-Path (Get-Location) ('relogios-'+(Get-Date -Format 'yyyyMMdd-HHmmss')+'.txt')
@('i mono_ns sistema_ns raw_ns windows_100ns utc_100ns') + $rows | Set-Content -LiteralPath $file -Encoding ascii
Write-Output $file
