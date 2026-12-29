# SPDX-License-Identifier: MIT OR GPL-3.0-only
param([Parameter(Mandatory=$true)][string]$Stage)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms
$base = Join-Path $env:LOCALAPPDATA 'CourseFlowByAvanish'
$version = '2.1.3'
$uninstallKey = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\CourseFlowByAvanish'
if ([Environment]::Is64BitOperatingSystem -eq $false) { throw 'CourseFlow requires 64-bit Windows 10 or 11.' }
if ([System.Windows.Forms.MessageBox]::Show(
    "Install CourseFlow by Avanish $version? The first installation downloads GTK, GStreamer and Python from official MSYS2 repositories (a substantial download). Courses and saved study data are not modified.",
    'CourseFlow Setup','OKCancel','Information') -ne [System.Windows.Forms.DialogResult]::OK) { return }

New-Item -ItemType Directory -Path $base -Force | Out-Null
$log = Join-Path $base 'setup.log'
$marker = Join-Path $base 'courseflow-installation.txt'
if ((Get-ChildItem -LiteralPath $base -Force | Where-Object { $_.Name -notin @('setup.log','courseflow-installation.txt') } | Select-Object -First 1)) -and !(Test-Path -LiteralPath $marker)) {
    throw "The installation directory already contains unrelated files: $base"
}
[IO.File]::WriteAllText($marker,'CourseFlow by Avanish')
Start-Transcript -Path $log -Force | Out-Null
function Run-Msys([string]$Command, [switch]$AllowFailure) {
    Write-Host "> $Command"
    & $script:bash --login -c $Command
    $script:code = $LASTEXITCODE
    if (($script:code -ne 0) -and !$AllowFailure) { throw "MSYS2 command failed (exit $script:code). See $log. Re-run the installer with internet access." }
}
try {
    Write-Host "CourseFlow by Avanish $version — Windows x64"
    Write-Host "Setup log: $log"
    # Do not replace a running copy. Never touch its database or media.
    if (Test-Path -LiteralPath (Join-Path $base 'runtime-path.txt')) {
        $stored = [IO.File]::ReadAllText((Join-Path $base 'runtime-path.txt')).Trim()
        $runtime = $stored
        $runtimeParent = Split-Path -Parent $runtime
    } else {
        $runtimeParent = Join-Path $base 'runtime'
        if ($runtimeParent -notmatch '^[A-Za-z]:[\\A-Za-z0-9_.-]+$' -or $runtimeParent.Length -gt 90) {
            $picker = New-Object System.Windows.Forms.FolderBrowserDialog
            $picker.Description = 'Choose a short, writable ASCII-only folder with no spaces for the CourseFlow runtime.'
            if ($picker.ShowDialog() -ne 'OK') { throw 'Runtime location was not selected.' }
            $runtimeParent = Join-Path $picker.SelectedPath 'CourseFlowRuntime'
        }
        if ($runtimeParent -notmatch '^[A-Za-z]:[\\A-Za-z0-9_.-]+$' -or $runtimeParent.Length -gt 90 -or $runtimeParent -notmatch '^[A-Za-z]:\\') {
            throw 'Choose a local drive folder with no spaces, non-ASCII characters or long paths.'
        }
        $runtime = Join-Path $runtimeParent 'msys64'
        if ((Test-Path -LiteralPath $runtimeParent) -and !(Test-Path -LiteralPath (Join-Path $runtimeParent 'courseflow-runtime.txt'))) {
            throw "This runtime folder is not owned by CourseFlow: $runtimeParent"
        }
        New-Item -ItemType Directory -Path $runtimeParent -Force | Out-Null
        [IO.File]::WriteAllText((Join-Path $runtimeParent 'courseflow-runtime.txt'), 'CourseFlow by Avanish private runtime')
        [IO.File]::WriteAllText((Join-Path $base 'runtime-path.txt'),$runtime)
    }
    if (!(Test-Path -LiteralPath (Join-Path $runtimeParent 'courseflow-runtime.txt'))) { throw 'Refusing to change an unrecognized runtime directory.' }
    if (Get-CimInstance Win32_Process -Filter "Name = 'pythonw.exe' OR Name = 'python.exe'" | Where-Object { $_.ExecutablePath -and $_.ExecutablePath.StartsWith($runtime,[StringComparison]::OrdinalIgnoreCase) }) {
        throw 'Close CourseFlow before installing an update.'
    }
    $script:bash = Join-Path $runtime 'usr\bin\bash.exe'
    if (!(Test-Path -LiteralPath $bash)) {
        Write-Host 'Downloading the official MSYS2 bootstrap and checking SHA-256...'
        $url = 'https://github.com/msys2/msys2-installer/releases/download/2026-12-16/msys2-base-x86_64-20261216.sfx.exe'
        $archive = Join-Path $Stage 'msys2-bootstrap.exe'
        $checksumFile = Join-Path $Stage 'msys2-bootstrap.sha256'
        [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
        $ProgressPreference = 'SilentlyContinue'
        Invoke-WebRequest -Uri ($url + '.sha256') -UseBasicParsing -OutFile $checksumFile
        $text = [IO.File]::ReadAllText($checksumFile)
        $match = [regex]::Match($text,'(?i)(?<![0-9a-f])[0-9a-f]{64}(?![0-9a-f])')
        if (!$match.Success) { throw 'Unable to verify MSYS2 bootstrap checksum.' }
        Invoke-WebRequest -Uri $url -UseBasicParsing -OutFile $archive
        if ((Get-FileHash -Algorithm SHA256 -LiteralPath $archive).Hash -ne $match.Value) { throw 'MSYS2 bootstrap checksum mismatch.' }
        $p = Start-Process -FilePath $archive -ArgumentList @('-y',('-o' + $runtimeParent)) -Wait -PassThru
        if ($p.ExitCode -ne 0 -or !(Test-Path -LiteralPath $bash)) { throw 'MSYS2 extraction failed.' }
        Remove-Item -LiteralPath $archive,$checksumFile -Force
    }
    $env:MSYSTEM = 'UCRT64'
    $env:CHERE_INVOKING = '1'
    $env:MSYS2_PATH_TYPE = 'minimal'
    Write-Host 'Updating the private runtime (pacman verifies signed packages)...'
    Run-Msys 'true'
    # Core MSYS2 updates may close their shell. A fresh invocation performs
    # the remaining upgrades. Do not install into a partly upgraded runtime.
    Run-Msys 'pacman -Syu --noconfirm' -AllowFailure
    Run-Msys 'pacman -Syu --noconfirm' -AllowFailure
    Run-Msys 'pacman -Syu --noconfirm'
    $packages = @('python','python-gobject','python-cairo','gtk4','libadwaita',
                  'adwaita-icon-theme','poppler','librsvg','gstreamer','gst-python',
                  'gst-plugins-base','gst-plugins-good','gst-plugins-bad','gst-plugins-ugly',
                  'gst-plugins-rs','gst-libav','ffmpeg')
    $names = ($packages | ForEach-Object { 'mingw-w64-ucrt-x86_64-' + $_ }) -join ' '
    Run-Msys ('pacman -S --needed --noconfirm ' + $names)
    # Remove superseded package archives where possible.
    Run-Msys 'pacman -Sc --noconfirm' -AllowFailure
    . ([scriptblock]::Create([IO.File]::ReadAllText((Join-Path $Stage 'app\runtime.ps1'))))
    $prefix = Set-CourseFlowRuntime $base $runtime
    $python = Join-Path $prefix 'bin\python.exe'
    Write-Host 'Checking the native GTK, PDF and GStreamer playback runtime...'
    Push-Location (Join-Path $Stage 'app')
    try {
        & $python -B -s windows_preflight.py
        if ($LASTEXITCODE -ne 0) { throw 'GTK/media runtime self-check failed.' }
        & (Join-Path $prefix 'bin\ffprobe.exe') -version | Select-Object -First 1
        if ($LASTEXITCODE -ne 0) { throw 'ffprobe self-check failed.' }
        & $python -B -s courseflow.py --version
        if ($LASTEXITCODE -ne 0) { throw 'CourseFlow version check failed.' }
    } finally { Pop-Location }
    Write-Host 'Installing CourseFlow source and shortcuts...'
    $app = Join-Path $base 'app'
    $next = Join-Path $base 'app.next'
    $previous = Join-Path $base 'app.previous'
    if (Test-Path -LiteralPath $next) { Remove-Item -LiteralPath $next -Recurse -Force }
    Copy-Item -LiteralPath (Join-Path $Stage 'app') -Destination $next -Recurse
    if (Test-Path -LiteralPath $previous) { Remove-Item -LiteralPath $previous -Recurse -Force }
    if (Test-Path -LiteralPath $app) { Move-Item -LiteralPath $app -Destination $previous }
    try { Move-Item -LiteralPath $next -Destination $app }
    catch { if (!(Test-Path -LiteralPath $app) -and (Test-Path -LiteralPath $previous)) { Move-Item -LiteralPath $previous -Destination $app }; throw }
    Copy-Item -LiteralPath (Join-Path $Stage 'CourseFlow.exe') -Destination (Join-Path $base 'CourseFlow.exe') -Force
    Copy-Item -LiteralPath (Join-Path $Stage 'Uninstall CourseFlow.exe') -Destination (Join-Path $base 'Uninstall CourseFlow.exe') -Force
    Copy-Item -LiteralPath (Join-Path $Stage 'CourseFlow.ico') -Destination (Join-Path $base 'CourseFlow.ico') -Force
    if (Test-Path -LiteralPath $previous) { Remove-Item -LiteralPath $previous -Recurse -Force }
    $shell = New-Object -ComObject WScript.Shell
    $link = $shell.CreateShortcut((Join-Path ([Environment]::GetFolderPath('Programs')) 'CourseFlow by Avanish.lnk'))
    $link.TargetPath = Join-Path $base 'CourseFlow.exe'
    $link.WorkingDirectory = $base
    $link.IconLocation = (Join-Path $base 'CourseFlow.ico') + ',0'
    $link.Save()
    New-Item -Path $uninstallKey -Force | Out-Null
    foreach ($prop in @{
        DisplayName='CourseFlow by Avanish';DisplayVersion=$version;Publisher='Avanish';
        InstallLocation=$base;UninstallString=('"'+(Join-Path $base 'Uninstall CourseFlow.exe')+'"');
        DisplayIcon=(Join-Path $base 'CourseFlow.ico')
    }.GetEnumerator()) { New-ItemProperty -Path $uninstallKey -Name $prop.Key -Value $prop.Value -PropertyType String -Force | Out-Null }
    New-ItemProperty -Path $uninstallKey -Name NoModify -Value 1 -PropertyType DWord -Force | Out-Null
    New-ItemProperty -Path $uninstallKey -Name NoRepair -Value 1 -PropertyType DWord -Force | Out-Null
    Write-Host 'Installation completed. CourseFlow is available in Start.'
    if ([System.Windows.Forms.MessageBox]::Show("CourseFlow $version is installed. Open it now?",'CourseFlow Setup','YesNo','Information') -eq 'Yes') {
        Start-Process -FilePath (Join-Path $base 'CourseFlow.exe')
    }
} finally { Stop-Transcript | Out-Null }
