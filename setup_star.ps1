#requires -Version 5.1
<#
.SYNOPSIS
    One-command setup for STAR Language: file icon, Windows context menu,
    and VS Code extension.

.DESCRIPTION
    This script does everything needed to make STAR Language (.st) files
    show the STAR logo icon and run from the right-click menu, both in
    Windows Explorer and in Visual Studio Code.

    It performs three steps:

    1. Registers the .st extension under HKEY_CURRENT_USER (no admin needed)
       so Windows Explorer shows the STAR icon and a "Run with STAR
       Language" context-menu command.

    2. Installs the bundled VS Code extension (.vsix) if the `code` CLI is
       available, so .st files get the STAR icon in VS Code's Explorer.

    3. Prints the one manual step that remains: selecting the "STAR Language
       Icons" file icon theme in VS Code (VS Code does not let extensions
       force a theme change).

    Run once after installing STAR Language:

        .\setup_star.ps1

    Re-run whenever you move or reinstall STAR Language.

.NOTES
    File extension: .st
    Icon:           star_language/icon.ico  (ships with the package)
    VS Code:        vscode-star-language/star-language-1.0.0.vsix
#>

param(
    [switch] $SkipVsCode,
    [switch] $Force
)

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

Write-Host "=== STAR Language setup ===" -ForegroundColor Cyan
Write-Host ""

# ---------------------------------------------------------------------------
# Locate the star_language package directory
# ---------------------------------------------------------------------------
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition -Resolve

$candidates = @()

if (Test-Path (Join-Path $scriptDir 'icon.ico')) {
    $candidates += $scriptDir
}
$pkgDir = Join-Path $scriptDir 'star_language'
if (Test-Path (Join-Path $pkgDir 'icon.ico')) {
    $candidates += $pkgDir
}

try {
    $sitePackages = python -c "import site, sys; print('\n'.join(site.getsitepackages() + [site.getusersitepackages()]))" 2>$null
    foreach ($sp in ($sitePackages -split "`n")) {
        $sp = $sp.Trim()
        if ($sp) {
            $spkg = Join-Path $sp 'star_language'
            if (Test-Path (Join-Path $spkg 'icon.ico')) {
                $candidates += $spkg
            }
        }
    }
} catch {
    # python may not be on PATH; ignore
}

$candidates += $scriptDir

$starLangDir = $null
foreach ($cand in $candidates) {
    if (Test-Path (Join-Path $cand 'icon.ico')) {
        $starLangDir = $cand
        break
    }
}

if (-not $starLangDir) {
    Write-Error "Could not locate star_language/icon.ico. Run this script from the STAR Language repository folder."
    exit 1
}

$iconPath = Join-Path $starLangDir 'icon.ico'
Write-Host "Found STAR package: $starLangDir"
Write-Host "Using icon: $iconPath"
Write-Host ""

# ---------------------------------------------------------------------------
# Step 1: Register .st file type in Windows Explorer
# ---------------------------------------------------------------------------
Write-Host "Step 1 of 3: Registering .st file type in Windows..." -ForegroundColor Cyan

$progId = 'StarLanguage.File'
$runCommand = $null

# Prefer the `star` executable; fall back to python -m
$starExe = Get-Command 'star' -ErrorAction SilentlyContinue
if ($starExe) {
    $runCommand = '"star" run "%1"'
    Write-Host "  Run command: $runCommand"
} else {
    $pythonExe = Get-Command 'python' -ErrorAction SilentlyContinue
    if (-not $pythonExe) {
        Write-Error "Neither `star` nor `python` is on PATH. Install STAR Language first."
        exit 1
    }
    $runCommand = '"python" -m star_language run "%1"'
    Write-Host "  Run command: $runCommand (python fallback)"
}

try {
    $classes = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey('Software\Classes', $true)

    $stKey = $classes.CreateSubKey('.st')
    $stKey.SetValue('', $progId)
    $stKey.Close()

    $progKey = $classes.CreateSubKey($progId)
    $progKey.SetValue('', 'STAR Language Source File')
    $progKey.SetValue('FriendlyTypeName', 'STAR Language Source File')

    $iconKey = $progKey.CreateSubKey('DefaultIcon')
    $iconKey.SetValue('', $iconPath)
    $iconKey.Close()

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

    Write-Host "  .st registered -> $progId" -ForegroundColor Green
}
catch {
    Write-Error "Failed to write registry keys: $_"
    exit 1
}

Write-Host ""

# ---------------------------------------------------------------------------
# Step 2: Install VS Code extension
# ---------------------------------------------------------------------------
if ($SkipVsCode) {
    Write-Host "Step 2 of 3: Skipping VS Code (-SkipVsCode)." -ForegroundColor Yellow
    Write-Host ""
} else {
    Write-Host "Step 2 of 3: Installing VS Code extension..." -ForegroundColor Cyan

    $codeExe = Get-Command 'code' -ErrorAction SilentlyContinue

    $vsixDir = Join-Path $scriptDir 'vscode-star-language'
$vsixPath = Join-Path $vsixDir 'star-language-1.0.0.vsix'

    if (-not $codeExe) {
        Write-Host "  `code` CLI not found. VS Code extension not installed." -ForegroundColor Yellow
        Write-Host "  To install manually, open VS Code and run:"
        Write-Host "    Extensions: Install from VSIX...  ->  $vsixPath"
    } elseif (-not (Test-Path $vsixPath)) {
        Write-Host "  VSIX not found at $vsixPath" -ForegroundColor Yellow
        Write-Host "  Build it first: cd vscode-star-language && npx vsce package"
    } else {
        $savedErrorPref = $ErrorActionPreference
        $ErrorActionPreference = 'Continue'
        $installOutput = cmd /c "code --install-extension `"$vsixPath`"" 2>&1
        $ErrorActionPreference = $savedErrorPref
        if ($LASTEXITCODE -eq 0) {
            Write-Host "  VS Code extension installed." -ForegroundColor Green
        } else {
            Write-Host "  `code --install-extension` returned exit code $LASTEXITCODE." -ForegroundColor Yellow
            if ($installOutput) { Write-Host "  $installOutput" }
            Write-Host "  Try manually: code --install-extension `"$vsixPath`""
        }
    }

    Write-Host ""
}

# ---------------------------------------------------------------------------
# Step 3: Final instructions
# ---------------------------------------------------------------------------
Write-Host "Step 3 of 3: Done." -ForegroundColor Cyan
Write-Host ""
Write-Host "Windows Explorer: Right-click any .st file -> 'Run with STAR Language'." -ForegroundColor Green
Write-Host "If the icon doesn't appear right away, restart Explorer or log out and back in."
Write-Host ""
Write-Host "Visual Studio Code: one manual step remains - VS Code does not let extensions"
Write-Host "switch the file icon theme automatically:"
Write-Host "  Ctrl+Shift+P -> 'File Icon Theme: STAR Language Icons'"
Write-Host ""
Write-Host "After that, .st files show the STAR logo icon in VS Code's Explorer."
Write-Host ""
Write-Host "Setup complete." -ForegroundColor Green
