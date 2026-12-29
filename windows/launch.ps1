# SPDX-License-Identifier: MIT OR GPL-3.0-only
param([string]$Base)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms
try {
    $runtime = [IO.File]::ReadAllText((Join-Path $Base 'runtime-path.txt')).Trim()
    . ([scriptblock]::Create([IO.File]::ReadAllText((Join-Path $Base 'app\runtime.ps1'))))
    $prefix = Set-CourseFlowRuntime $Base $runtime
    $python = Join-Path $prefix 'bin\pythonw.exe'
    if (!(Test-Path -LiteralPath $python)) { throw 'Runtime is missing. Re-run the CourseFlow installer.' }
    $env:COURSEFLOW_INSTALL_ROOT = $Base
    $wrapper = Join-Path $Base 'app\windows_entry.py'
    $p = Start-Process -FilePath $python -ArgumentList @('-B','-s', ('"' + $wrapper + '"')) -WorkingDirectory (Join-Path $Base 'app') -PassThru -Wait
    if ($p.ExitCode -ne 0) { throw "CourseFlow exited with code $($p.ExitCode). See $Base\courseflow.log or re-run the installer to repair the runtime." }
} catch {
    [void][System.Windows.Forms.MessageBox]::Show($_.Exception.Message,'CourseFlow by Avanish','OK','Error')
}
