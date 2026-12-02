# 在 Windows 上启动 CM9 模拟器（已验证可用）
# 用法：.\40_run_emulator.ps1
# 前提：镜像放在 F:\AndroidEmu\images\CyanogenMod 9 (Android 4.0.4)\images\
#       四件：kernel-qemu / ramdisk.img / system.img / userdata.img

$emu = 'F:\AndroidEmu'
$adb = Join-Path $emu 'tools\platform-tools\adb.exe'
$images = Join-Path $emu 'images\CyanogenMod 9 (Android 4.0.4)\images'

# 内存上限就是 1GB，不要往上加（-memory 2048 会在创建虚拟内存时直接退出）
$mem = '1024'

$q = { param($s) if ($s -match '\s') { '"' + $s + '"' } else { $s } }

$argStr = @(
  '-avd', 'CyanogenMod_9_Android_404',
  '-sysdir', (& $q $images),
  '-kernel', (& $q (Join-Path $images 'kernel-qemu')),
  '-ramdisk', (& $q (Join-Path $images 'ramdisk.img')),
  '-system', (& $q (Join-Path $images 'system.img')),
  '-initdata', (& $q (Join-Path $images 'userdata.img')),
  '-partition-size', '1024',
  '-memory', $mem,
  '-port', '5554',
  '-skin', '320x480',
  '-gpu', 'on',
  '-qemu', '-cpu', 'cortex-a8'
) -join ' '

$env:ANDROID_AVD_HOME = Join-Path $emu 'avd'
$env:Path = "$emu\tools\lib;$emu\tools\lib\gles_mesa;$emu\tools;" + $env:Path

Start-Process -FilePath (Join-Path $emu 'tools\emulator-arm.exe') `
  -ArgumentList $argStr `
  -WorkingDirectory (Join-Path $emu 'tools')

Write-Output 'emulator started, console 5554 / adb 5555'
