# CyanogenMod 9 (Android 4.0.4) QEMU/goldfish 移植

把 LG P500（博通 bcm21553 平台）的 CyanogenMod 9 卡刷包，改造到 2012 年版老金鱼 QEMU 引擎（`emulator-arm`，API15 世代）上启动。

引擎本身是 32 位 goldfish：内存上限 1GB（guest 实际可见约 731MB），CPU 为 TCG 软件模拟 cortex-a8。

## 验收状态

| 项目 | 结果 |
|---|---|
| 启动到桌面 | 通过，`sys.boot_completed=1` |
| 画面输出 | 通过（需应用 `libui.so` 偏移补丁） |
| 触摸 / 按键事件 | 全部送达。`/dev/input/event0` 名为 `qwerty2`，同时具备 KEY/REL/ABS，ABS_X 0–319、ABS_Y 0–479、ABS_MT_SLOT max 9 |
| 滑动手感 | 滞后。受引擎渲染上限限制，详见 `docs/已知限制.md` |

## 关键问题与解法

原包的图形栈是博通的：`gralloc.bcm21553` + `hwcomposer.bcm21553`，显存走 `/dev/pmem` 分配。老金鱼没有 `/dev/pmem*`，开机直接白屏。

换成 goldfish 的 gralloc 之后仍然是白屏。用 capstone 反汇编 `libui.so` 后发现，`FramebufferNativeWindow` 按 AOSP 旧布局读取 framebuffer 结构，而 goldfish gralloc 实际写入的结构比它预期的少 8 字节 —— `setSwapInterval` 拿到的是一根错位的 buffer handle，每一帧都在 handle 校验处被打回。

补丁只改三处 Thumb 立即数，各减 8。这三处虚拟地址与文件偏移一致，可以直接改字节：

| 虚拟地址 | 处理 |
|---|---|
| `0xf75e` | 立即数 -8 |
| `0xf8de` | 立即数 -8 |
| `0xf746` | 立即数 -8 |

写入用 `debugfs -w` 在位 `rm` + `write`，避免整树重打包（整树重打包会让 execve 全盘 Permission denied）。改完 `e2fsck -fn` 校验干净。这就是 Release 里的 v6 镜像。

## 目录说明

- `docs/移植记录.md` — 完整过程，每一步附实测数据
- `docs/已知限制.md` — 性能上限的量化结论，以及试过无效的方案（避免重复踩）
- `scripts/disasm.py` — capstone 反汇编定位 `libui.so` 的偏移
- `scripts/scanstr.py` — 扫描镜像内字符串
- `scripts/40_run_emulator.ps1` — Windows 侧起机脚本

## 镜像

Release 附件 `cm9_v6_system.zip` 解包得到 `system.img`，440,401,920 字节，MD5 `3d085761e2161ea3ced4e626aaec22d1`。

放到 AVD 的 `images\` 目录里替换原 `system.img` 即可，不需要重建 data 分区。原始未打补丁的包 MD5 为 `1D2247CC6ABEAC7CDAB30B339FB84F50`，需要回滚时用它。
