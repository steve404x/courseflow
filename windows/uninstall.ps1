# SPDX-License-Identifier: MIT OR GPL-3.0-only
param([string]$Base)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms
try {
    if ([System.Windows.Forms.MessageBox]::Show('Remove CourseFlow and its private runtime? Your study database and course folders will be kept.','CourseFlow Uninstall','YesNo','Question') -ne 'Yes') { return }
    $expected = Join-Path $env:LOCALAPPDATA 'CourseFlowByAvanish'
    if ($Base -ne $expected -or !(Test-Path -LiteralPath (Join-Path $Base 'courseflow-installation.txt'))) { throw 'Unrecognized CourseFlow installation directory.' }
    $runtime = [IO.File]::ReadAllText((Join-Path $Base 'runtime-path.txt')).Trim()
    $parent = Split-Path -Parent $runtime
    if (Get-CimInstance Win32_Process -Filter "Name = 'pythonw.exe' OR Name = 'python.exe'" | Where-Object { $_.ExecutablePath -and $_.ExecutablePath.StartsWith($runtime,[StringComparison]::OrdinalIgnoreCase) }) { throw 'Close CourseFlow first.' }
    if ((Split-Path -Leaf $runtime) -eq 'msys64' -and (Test-Path -LiteralPath (Join-Path $parent 'courseflow-runtime.txt'))) {
        Remove-Item -LiteralPath $runtime -Recurse -Force
        Remove-Item -LiteralPath (Join-Path $parent 'courseflow-runtime.txt') -Force
        if (!(Get-ChildItem -LiteralPath $parent -Force | Select-Object -First 1)) { Remove-Item -LiteralPath $parent }
    }
    Remove-Item -LiteralPath (Join-Path ([Environment]::GetFolderPath('Programs')) 'CourseFlow by Avanish.lnk') -ErrorAction SilentlyContinue
    Remove-Item -Path 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\CourseFlowByAvanish' -Recurse -Force -ErrorAction SilentlyContinue
    # The native uninstaller launcher exits immediately after starting this process.
    Set-Location $env:TEMP
    foreach ($name in @('app','app.next','app.previous','CourseFlow.exe','Uninstall CourseFlow.exe','CourseFlow.ico','runtime-path.txt','courseflow-installation.txt','setup.log','courseflow.log','gst-registry.bin')) {
        $path = Join-Path $Base $name
        if (Test-Path -LiteralPath $path) { Remove-Item -LiteralPath $path -Recurse -Force }
    }
    if (!(Get-ChildItem -LiteralPath $Base -Force | Select-Object -First 1)) { Remove-Item -LiteralPath $Base }
    [void][System.Windows.Forms.MessageBox]::Show('CourseFlow was removed. Your study data is still available in LocalAppData\avanish.courseflow.','CourseFlow Uninstall','OK','Information')
} catch { [void][System.Windows.Forms.MessageBox]::Show($_.Exception.Message,'CourseFlow Uninstall','OK','Error') }
