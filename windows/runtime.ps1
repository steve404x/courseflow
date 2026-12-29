# SPDX-License-Identifier: MIT OR GPL-3.0-only
# Private, application-specific runtime. Changes are scoped to this process.
function Set-CourseFlowRuntime([string]$Base, [string]$Runtime) {
    $prefix = Join-Path $Runtime 'ucrt64'
    $env:PATH = (Join-Path $prefix 'bin') + ';' + $env:PATH
    $env:GI_TYPELIB_PATH = Join-Path $prefix 'lib\girepository-1.0'
    $env:GIO_EXTRA_MODULES = Join-Path $prefix 'lib\gio\modules'
    $env:GSETTINGS_SCHEMA_DIR = Join-Path $prefix 'share\glib-2.0\schemas'
    $env:XDG_DATA_DIRS = Join-Path $prefix 'share'
    $env:GST_PLUGIN_SYSTEM_PATH_1_0 = Join-Path $prefix 'lib\gstreamer-1.0'
    $env:GST_PLUGIN_PATH_1_0 = Join-Path $prefix 'lib\gstreamer-1.0'
    $scanner = Join-Path $prefix 'libexec\gstreamer-1.0\gst-plugin-scanner.exe'
    if (Test-Path -LiteralPath $scanner) { $env:GST_PLUGIN_SCANNER = $scanner }
    $env:GST_REGISTRY = Join-Path $Base 'gst-registry.bin'
    $env:PYTHONNOUSERSITE = '1'
    Remove-Item Env:PYTHONHOME, Env:PYTHONPATH -ErrorAction SilentlyContinue
    return $prefix
}
