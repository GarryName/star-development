#requires -Version 5.1
<#
.SYNOPSIS
    Registers the .st file extension with Windows Explorer so STAR Language
    source files show the STAR logo icon and get a "Run with STAR Language"
    context-menu command.

.DESCRIPTION
    This script locates the STAR Language installation (or falls back to the
    folder containing this script), then writes the registry keys needed for
    Windows to show the bundled icon.ico on *.st files and to run them with
    `python -m star_language run "%1"` (or the `star` executable when on PATH).

    Run once after installing STAR Language. Administrator rights are not
    required; keys are written under HKEY_CURRENT_USER so they apply to your
    user account only.

.NOTES
    File extension: .st   (all STAR examples use .st)
    Icon:       star_language/icon.ico  (shipped with the package)
#>

param(
    [switch] $Force
)

$ErrorActionPreference = 'Stop'

# ---------------------------------------------------------------------------
# Locate the star_language package directory
# ---------------------------------------------------------------------------
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition -Resolve

# Candidate locations, in priority order:
$candidates = @()

# 1. If this script lives inside a star_language package folder (source checkout)
if (Test-Path (Join-Path $scriptDir 'icon.ico')) {
    $candidates += $scriptDir
}
if (Test-Path (Join-Path $scriptDir 'star_language' 'icon.ico')) {
    $candidates += (Join-Path $scriptDir 'star_language')
}

# 2. An installed package: search site-packages directories
try {
    $sitePackages = python -c "import site, sys; print('\n'.join(site.getsitepackages() + [site.getusersitepackages()]))" 2>$null
    foreach ($sp in ($sitePackages -split "`n")) {
        $sp = $sp.Trim()
        if ($sp -and (Test-Path (Join-Path $sp 'star_language' 'icon.ico'))) {
            $candidates += (Join-Path $sp 'star_language')
        }
    }
} catch {
    # python may not be on PATH; ignore
}

# 3. Fall back to the script directory itself
$candidates += $scriptDir

$starLangDir = $null
foreach ($cand in $candidates) {
    if (Test-Path (Join-Path $cand 'icon.ico')) {
        $starLangDir = $cand
        break
    }
}

if (-not $starLangDir) {
    Write-Error "Could not locate star_language/icon.ico. Install STAR Language first, or run this script from the repository folder."
    exit 1
}

$iconPath = Join-Path $starLangDir 'icon.ico'
Write-Host "Using STAR icon: $iconPath"

# ---------------------------------------------------------------------------
# Decide the run command: prefer the `star` executable, fall back to python -m
# ---------------------------------------------------------------------------
$starExe = Get-Command 'star' -ErrorAction SilentlyContinue
if ($starExe) {
    $runCommand = '"star" run "%1"'
    Write-Host "Using `star` executable: $($starExe.Source)"
} else {
    $pythonExe = Get-Command 'python' -ErrorAction SilentlyContinue
    if (-not $pythonExe) {
        Write-Error "Neither `star` nor `python` is on PATH. Install STAR Language and add it to PATH, then re-run."
        exit 1
    }
    $runCommand = '"python" -m star_language run "%1"'
    Write-Host "Using python -m star_language: $($pythonExe.Source)"
}

# ---------------------------------------------------------------------------
# Write registry keys under HKCU (no admin required)
# ---------------------------------------------------------------------------
$regRoot = 'HKCU:\Software\Classes'
$progId = 'StarLanguage.File'

try {
    # Extension mapping
    New-Item -Path "$regRoot\.st" -Force | Out-Null
    Set-ItemProperty -Path "$regRoot\.st" -Name '' -Value $progId -Force

    # Prog ID
    New-Item -Path "$regRoot\$progId" -Force | Out-Null
    Set-ItemProperty -Path "$regRoot\$progId" -Name '' -Value 'STAR Language Source File' -Force
    Set-ItemProperty -Path "$regRoot\$progId" -Name 'FriendlyTypeName' -Value 'STAR Language Source File' -Force

    # Default icon
    New-Item -Path "$regRoot\$progId\DefaultIcon" -Force | Out-Null
    Set-ItemProperty -Path "$regRoot\$progId\DefaultIcon" -Name '' -Value $iconPath -Force

    # Shell commands
    $shellPath = "$regRoot\$progId\shell"
    New-Item -Path "$shellPath\run" -Force | Out-Null
    Set-ItemProperty -Path "$shellPath\run" -Name '' -Value 'Run with STAR Language' -Force
    New-Item -Path "$shellPath\run\command" -Force | Out-Null
    Set-ItemProperty -Path "$shellPath\run\command" -Name '' -Value $runCommand -Force

    New-Item -Path "$shellPath\edit" -Force | Out-Null
    Set-ItemProperty -Path "$shellPath\edit" -Name '' -Value 'Edit' -Force
    New-Item -Path "$shellPath\edit\command" -Force | Out-Null
    Set-ItemProperty -Path "$shellPath\edit\command" -Name '' -Value '"notepad.exe" "%1"' -Force

    Write-Host "`nRegistered .st files with the STAR icon." -ForegroundColor Green
    Write-Host "Right-click any .st file -> 'Run with STAR Language'."
    Write-Host "If the icon doesn't appear immediately, restart Explorer or log out and back in."
}
catch {
    Write-Error "Failed to write registry keys: $_"
    exit 1
}
