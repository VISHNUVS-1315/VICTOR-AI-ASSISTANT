$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$desktop = [Environment]::GetFolderPath('DesktopDirectory')
$pythonw = Join-Path $root '.venv-native\Scripts\pythonw.exe'
if (-not (Test-Path $pythonw)) { throw 'Run setup-native.bat first.' }
$sh = New-Object -ComObject WScript.Shell
$link = $sh.CreateShortcut((Join-Path $desktop 'VICTOR.lnk'))
$link.TargetPath = $pythonw
$link.Arguments = '"' + (Join-Path $root 'desktop_app.py') + '"'
$link.WorkingDirectory = $root
$link.Description = 'VICTOR local desktop AI assistant'
$link.IconLocation = $pythonw + ',0'
$link.Save()
Write-Host 'Created VICTOR desktop shortcut.'
