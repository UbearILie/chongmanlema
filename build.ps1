# 重新打包 exe：python -m pip install -r requirements.txt 后运行本脚本
Set-Location $PSScriptRoot
python -X utf8 -c "import icons; icons.save_app_ico('app.ico')"
python -m PyInstaller --noconfirm --clean --onefile --windowed --name "充满了吗" --icon app.ico `
  --version-file version_info.txt `
  --hidden-import winsdk.windows.devices.enumeration `
  --hidden-import winsdk.windows.devices.bluetooth `
  --hidden-import winsdk.windows.devices.bluetooth.genericattributeprofile `
  --hidden-import hid `
  app.py
Write-Output "输出: $PSScriptRoot\dist\充满了吗.exe"
