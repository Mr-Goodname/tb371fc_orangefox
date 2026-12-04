# OrangeFox Recovery for Lenovo TB371FC

联想小新 Pad Pro 12.7（2023 骁龙版，`TB371FC` / `spinel`）的非官方 OrangeFox R12.0 移植。0073 基于 Android 17（SDK 37），构建目标为 `twrp_TB371FC cp2a user`。

在 TB371FC A 槽实机确认启动、ADB、MTP 及当前 HyperOS 的用户 0 数据解锁。原生 Novatek 双击唤醒在 Recovery 启动时启用，双击亮屏仍需手动验收。USB 功能在连接后未首次完成枚举时会尝试一次软重连。

## 源码与构建

`manifest.xml` 固定 419 个上游仓库的提交，`patches/` 保存构建 0073 时对其中 23 个项目的改动。`source-lock.json` 记录每份补丁的 SHA‑256 和涉及的源码文件。补丁保留原有版权声明与各上游项目的许可证。OrangeFox 的 GPLv3 及版权说明见 [OrangeFox NOTICE](licenses/OrangeFox-NOTICE)。

在 x86‑64 Linux 上准备 Android 构建依赖、Git、Android `repo` 工具和 Python 3.10+。任选空目录作为源码目录并运行以下命令。完整 AOSP 检出需要充足磁盘空间，Soong 分析也需要较多内存。

```bash
# 从一个空目录执行
repo init --no-clone-bundle --no-tags \
  -u https://github.com/Mr-Goodname/tb371fc_orangefox.git \
  -b main -m manifest.xml
repo sync -c --no-clone-bundle --no-tags -j4
python3 .repo/manifests/apply-patches.py "$PWD"
bash .repo/manifests/build-recovery.sh "$PWD"
```

初次同步需要上游仓库仍提供锁定的 Git 对象。项目使用上游 TB371FC 设备树预编译输入，`build-inputs.json` 固定内核、DTB、DTBO 和打包用高通组件的摘要。构建脚本会校验这些输入。构建目标输出 `out/target/product/TB371FC/recovery.img`。这个配置沿用 A16 的八个 SELinux permissive 域，其他域仍按 Recovery 策略运行。生成的镜像含构建时间，重新构建后的 SHA‑256 可能不同。

## 0073 实机镜像记录

- 文件名 `OrangeFox-TB371FC-Android17-recovery-0073.img`
- 大小 88,641,536 字节
- SHA‑256 `c094d92ffe41b9376ab434563501a393f98de10f01d2db260f4e95b8d75118ab`

0073 使用固定设备树提交中附带的联想 `4.19.157-perf+` 预编译内核、DTB、DTBO 和高通专有组件。`build-inputs.json` 记录这些二进制输入的来源路径和 SHA‑256。可从 [0073 Release](https://github.com/Mr-Goodname/tb371fc_orangefox/releases/tag/v0073) 下载实机验证过的镜像和校验文件。

刷写目标为已解锁 TB371FC 当前 A 槽的 `recovery_a`。确认设备型号、槽位和镜像摘要后再执行。保留原 Recovery 的恢复路径。跨 ROM 或 OTA 的解密兼容性未经过普遍验证。
