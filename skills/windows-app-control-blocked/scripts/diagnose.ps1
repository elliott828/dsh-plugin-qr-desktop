<#
.SYNOPSIS
  Read-only diagnosis of Windows application control (Smart App Control / WDAC) blocking script launchers.

.DESCRIPTION
  Prints the Smart App Control state, enforcing policies, recent block events and, with -Probe, whether a
  batch file can start at all on this machine. Writes nothing outside %TEMP%, changes no settings.

.PARAMETER Probe
  Write a two-line batch file into %TEMP% and try to start it. Off by default.

.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -File diagnose.ps1 -Probe
#>
[CmdletBinding()]
param(
    [switch]$Probe
)

function Write-Section($text) {
    Write-Output ''
    Write-Output ('== ' + $text + ' ' + ('=' * [Math]::Max(0, 60 - $text.Length)))
}

Write-Section 'Smart App Control'

$state = $null
try {
    $state = (Get-ItemProperty -Path 'HKLM:\SYSTEM\CurrentControlSet\Control\CI\Policy' -Name 'VerifiedAndReputablePolicyState' -ErrorAction Stop).VerifiedAndReputablePolicyState
} catch {
    Write-Output '  state: not readable (key missing or access denied; try an elevated shell if it matters)'
}
if ($null -ne $state) {
    $meaning = switch ($state) {
        0 { 'off' }
        1 { 'ON (enforced) - scripts and untrusted apps are blocked' }
        2 { 'evaluation mode - blocks are not enforced yet' }
        default { 'unknown value' }
    }
    Write-Output ("  VerifiedAndReputablePolicyState = {0}  ->  {1}" -f $state, $meaning)
}

Write-Section 'Enforcing WDAC policies'

$ciDir = 'C:\Windows\System32\CodeIntegrity\CiPolicies\Active'
if (Test-Path $ciDir) {
    $policies = Get-ChildItem $ciDir -ErrorAction SilentlyContinue
    if ($policies) {
        $policies | ForEach-Object { Write-Output ('  ' + $_.Name) }
    } else {
        Write-Output '  none active'
    }
} else {
    Write-Output '  policy directory not readable'
}

Write-Section 'Recent blocks (CodeIntegrity 3033 / 3118)'

try {
    $events = Get-WinEvent -LogName 'Microsoft-Windows-CodeIntegrity/Operational' -MaxEvents 60 -ErrorAction Stop |
        Where-Object { $_.Id -in 3033, 3118 } |
        Select-Object -First 5
    if ($events) {
        foreach ($e in $events) {
            Write-Output ('  ' + $e.TimeCreated.ToString('MM-dd HH:mm:ss') + ' #' + $e.Id)
            $detail = ($e.Message -split "\r?\n" | Where-Object { $_ -match 'attempted|blocked|Deteails|Details' } | Select-Object -First 1)
            if ($detail) { Write-Output ('     ' + $detail.Trim()) }
        }
    } else {
        Write-Output '  no recent block events'
    }
} catch {
    Write-Output '  event log not readable: ' + $_.Exception.Message
}

Write-Section 'Launch test'

if (-not $Probe) {
    Write-Output '  skipped (run with -Probe to test whether a .bat can start)'
} else {
    $probeFile = Join-Path $env:TEMP ('ac-probe-' + [guid]::NewGuid().ToString('N').Substring(0, 8) + '.bat')
    try {
        Set-Content -Path $probeFile -Value @('@echo off', 'echo probe') -Encoding ascii
        try {
            Start-Process -FilePath $probeFile -WindowStyle Hidden -ErrorAction Stop
            Start-Sleep -Milliseconds 800
            Write-Output '  .bat in %TEMP%: start accepted (a block can still land asynchronously; re-run without -Probe to read the log)'
        } catch {
            Write-Output '  .bat in %TEMP%: BLOCKED'
            Write-Output ('     ' + $_.Exception.Message)
        }
    } finally {
        Remove-Item $probeFile -Force -ErrorAction SilentlyContinue
    }

    $python = Get-Command python -ErrorAction SilentlyContinue
    if ($python) {
        $realPyw = Join-Path (Split-Path $python.Source) 'pythonw.exe'
        Write-Output ('  python = ' + $python.Source)
        Write-Output ('  pythonw next to it = ' + $realPyw + '  exists=' + (Test-Path $realPyw))
        Write-Output '  Prefer that absolute path: the PATH entry may be a Microsoft Store alias stub.'
    } else {
        Write-Output '  python not on PATH'
    }
}

Write-Section 'Verdict'

if ($state -eq 1) {
    Write-Output '  Smart App Control is enforced: ship a signed-interpreter launcher (extension association or Win+R command), not a .bat or .lnk.'
} elseif ($state -eq 0) {
    Write-Output '  Smart App Control is off; a normal .bat launcher should work. If it still fails, read the block events above.'
} else {
    Write-Output '  State unreadable; trust the launch test above, not an assumption.'
}
