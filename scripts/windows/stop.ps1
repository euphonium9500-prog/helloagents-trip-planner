# Stop this project's backend, frontend, and their child processes.
# Usage: .\scripts\windows\stop.ps1     Preview: .\scripts\windows\stop.ps1 -WhatIf
[CmdletBinding(SupportsShouldProcess = $true, ConfirmImpact = 'Low')]
param()

$ErrorActionPreference = 'Stop'
$ProjectRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..')).TrimEnd('\')
$BackendDir = Join-Path $ProjectRoot 'backend'
$FrontendDir = Join-Path $ProjectRoot 'frontend'

function Test-ProjectService {
    param($ProcessInfo)

    if ($ProcessInfo.ProcessId -eq $PID) { return $false }
    $command = [string]$ProcessInfo.CommandLine
    $command = $command.Replace('/', '\')
    $executable = [string]$ProcessInfo.ExecutablePath
    $isBackend = $command -match '\buvicorn(?:\.exe)?\b' -and
        $command -match '\bapp\.api\.main:app\b'

    # Match the virtual environment path as well as the backend entry point.
    if ($ProcessInfo.Name -match '^(pythonw?|uvicorn)\.exe$' -and $isBackend) {
        foreach ($environmentDir in @('.venv', 'backend\venv')) {
            $prefix = (Join-Path $ProjectRoot $environmentDir) + '\'
            if ($executable.StartsWith($prefix, [StringComparison]::OrdinalIgnoreCase) -or
                $command.IndexOf($prefix, [StringComparison]::OrdinalIgnoreCase) -ge 0) {
                return $true
            }
        }
    }

    if ($ProcessInfo.Name -eq 'node.exe') {
        foreach ($entry in @('node_modules\vite\bin\vite', 'node_modules\.bin\vite')) {
            $vitePath = Join-Path $FrontendDir $entry
            if ($command.IndexOf($vitePath, [StringComparison]::OrdinalIgnoreCase) -ge 0) {
                return $true
            }
        }
    }

    # start.ps1 launches each service inside a dedicated PowerShell window.
    if ($ProcessInfo.Name -match '^(powershell|pwsh)\.exe$') {
        $frontendLaunch = "Set-Location '$FrontendDir'; npm"
        $backendLaunch = "Set-Location '$BackendDir';"
        return ($command.IndexOf($frontendLaunch, [StringComparison]::OrdinalIgnoreCase) -ge 0 -and
            $command -match '\bnpm(?:\.cmd)?\s+run\s+dev\b') -or
            ($isBackend -and $command.IndexOf($backendLaunch, [StringComparison]::OrdinalIgnoreCase) -ge 0)
    }
    return $false
}

try {
    $processes = @(Get-CimInstance Win32_Process -Property ProcessId, ParentProcessId, Name, ExecutablePath, CommandLine, CreationDate)
} catch {
    Write-Error "Cannot read process information. Try running PowerShell as administrator. $($_.Exception.Message)"
    exit 1
}

$targets = @{}
$queue = New-Object 'System.Collections.Generic.Queue[object]'
foreach ($processInfo in $processes) {
    if (Test-ProjectService $processInfo) {
        $queue.Enqueue($processInfo)
    }
}

# Take a snapshot of the process trees before stopping their parents.
$orderedTargets = New-Object 'System.Collections.Generic.List[object]'
while ($queue.Count -gt 0) {
    $processInfo = $queue.Dequeue()
    $processKey = [int]$processInfo.ProcessId
    if ($targets.ContainsKey($processKey) -or $processKey -eq $PID) { continue }
    $targets[$processKey] = $true
    $orderedTargets.Add($processInfo)
    foreach ($child in $processes) {
        if ($child.ParentProcessId -eq $processKey -and $child.CreationDate -ge $processInfo.CreationDate) {
            $queue.Enqueue($child)
        }
    }
}

if ($orderedTargets.Count -eq 0) {
    Write-Host 'No running services found for this project.' -ForegroundColor Yellow
    exit 0
}

$failed = $false
foreach ($processInfo in $orderedTargets) {
    $processKey = [int]$processInfo.ProcessId
    try {
        $current = Get-CimInstance Win32_Process -Filter "ProcessId = $processKey" -Property CreationDate
        # A stale PID must never stop a different process that reused it.
        if (-not $current -or $current.CreationDate -ne $processInfo.CreationDate) { continue }
        $description = "$($processInfo.Name) (PID $processKey)"
        if ($PSCmdlet.ShouldProcess($description, 'Stop project process')) {
            try {
                Stop-Process -Id $processKey -Force -ErrorAction Stop
                Write-Host "Stopped $description" -ForegroundColor Green
            } catch {
                if (Get-Process -Id $processKey -ErrorAction SilentlyContinue) { throw }
            }
        }
    } catch {
        $failed = $true
        Write-Warning "Could not stop PID ${processKey}: $($_.Exception.Message)"
    }
}

if ($failed) { exit 1 }
if (-not $WhatIfPreference) { Write-Host 'Project services stopped.' -ForegroundColor Green }
