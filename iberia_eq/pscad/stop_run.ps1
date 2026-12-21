# Stops one of this agent's own runs by process id: the queue's driver shells and the PSCAD instance whose solver runs in the given work folder (RUNLOG S34 sec 225).
# usage: powershell -NoProfile -File iberia_eq\pscad\stop_run.ps1 -Case v63k -Tag "--only v63k"
param([Parameter(Mandatory)][string]$Case, [Parameter(Mandatory)][string]$Tag)
$all = Get-CimInstance Win32_Process
$c = $all | Where-Object { $_.Name -eq 'cmd.exe' -and $_.CommandLine -like "*claude-main\$Case\*" }
$b = $all | Where-Object { $_.Name -eq 'bash.exe' -and $_.CommandLine -like "*$Tag*" -and $_.CommandLine -like "*iberia_eq/pscad/*" -and $_.CommandLine -notlike "*stop_run*" }
$g = $c | ForEach-Object { $q = $_.ParentProcessId; $all | Where-Object { $_.ProcessId -eq $q -and $_.Name -eq 'Pscad.exe' } }
"${Case}: drivers $($b.ProcessId -join ','), PSCAD $($g.ProcessId -join ',')"
foreach ($p in @($b) + @($g)) { if ($p) { taskkill /T /F /PID $p.ProcessId 2>$null | Out-Null } }
