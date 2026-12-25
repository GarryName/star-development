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
$pkgDir = Join-Path $scriptDir 'star_language'
if (Test-Path (Join-Path $pkgDir 'icon.ico')) {
    $candidates += $pkgDir
}

# 2. An installed package: search site-packages directories
try {
    $sitePackages = python -c "import site, sys; print('\n'.join(site.getsitepackages() + [site.getusersitepackages()]))" 2>$null
    foreach ($sp in ($sitePackages -split "`n")) {
        $sp = $sp.Trim()
        if ($sp) {
            $pkgDir = Join-Path $sp 'star_language'
            if (Test-Path (Join-Path $pkgDir 'icon.ico')) {
                $candidates += $pkgDir
            }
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
# Use the .NET registry API so we can set default (unnamed) values,
# which PowerShell's Set-ItemProperty rejects with -Name ''.
# ---------------------------------------------------------------------------
$progId = 'StarLanguage.File'

try {
    $classes = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey('Software\Classes', $true)

    # --- .st extension -> prog id (default value of the .st key) ---
    $stKey = $classes.CreateSubKey('.st')
    $stKey.SetValue('', $progId)
    $stKey.Close()

    # --- Prog ID key ---
    $progKey = $classes.CreateSubKey($progId)
    $progKey.SetValue('', 'STAR Language Source File')
    $progKey.SetValue('FriendlyTypeName', 'STAR Language Source File')

    # --- Default icon ---
    $iconKey = $progKey.CreateSubKey('DefaultIcon')
    $iconKey.SetValue('', $iconPath)
    $iconKey.Close()

    # --- Shell commands ---
    $shellKey = $progKey.CreateSubKey('shell')

    $runKey = $shellKey.CreateSubKey('run')
    $runKey.SetValue('', 'Run with STAR Language')
    $runCmdKey = $runKey.CreateSubKey('command')
    $runCmdKey.SetValue('', $runCommand)
    $runCmdKey.Close()
    $runKey.Close()

    $editKey = $shellKey.CreateSubKey('edit')
    $editKey.SetValue('', 'Edit')
    $editCmdKey = $editKey.CreateSubKey('command')
    $editCmdKey.SetValue('', '"notepad.exe" "%1"')
    $editCmdKey.Close()
    $editKey.Close()

    $shellKey.Close()
    $progKey.Close()
    $classes.Close()

    Write-Host "`nRegistered .st files with the STAR icon." -ForegroundColor Green
    Write-Host "Right-click any .st file -> 'Run with STAR Language'."
    Write-Host "If the icon doesn't appear immediately, restart Explorer or log out and back in."
}
catch {
    Write-Error "Failed to write registry keys: $_"
    exit 1
}
