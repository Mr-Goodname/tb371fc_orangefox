# OrangeFox R12.0 · TB371FC · Android 17 · 0075

联想小新 Pad Pro 12.7（2023 骁龙版，`TB371FC` / `spinel`）的非官方 Recovery。仅针对这一机型，**不是 HyperOS 系统包**。

[下载 v0075 镜像和校验文件](https://github.com/Mr-Goodname/tb371fc_orangefox/releases/tag/v0075) · [更新说明](RELEASE-0075.md) · [镜像校验报告](host-validation-0075.json) · [上一个发布版 v0073](https://github.com/Mr-Goodname/tb371fc_orangefox/releases/tag/v0073)

## 0075 修复了什么

0073 在解密后执行 **Format Data** 时，文件系统虽然已卸载，内核中的 `userdata` 映射却可能仍在占用原始分区。此时 F2FS 工具会拒绝独占打开设备，显示 `Error: In use by the system!`。

0075 记住本次挂载创建的映射身份。用户明确选择格式化后，Recovery 核对快照状态、设备号、UUID 和底层分区，停止相应的存储共享，正常卸载并通过 libdm 释放已核验的映射。确认原设备可独占访问后，才运行原生 F2FS 工具。成功后仅清理核验过的 userdata 加密目录，不将子目录作为整个 Metadata 分区擦除。任何阶段失败都不报告成功。

构建时固定高通解密启动脚本的输入，补齐 vendor 属性对构建编号、UUID 和日期的依赖，避免增量构建混入上次的设置。与 0073 逐项对比，4,127 个 ramdisk 条目中只有 `system/bin/recovery` 与两份构建信息 `prop.default`、`system/etc/fox.cfg` 内容不同。内核、DTB、DTBO、启动脚本、加密库及 SELinux 策略不变。**与 0073 一样，全局 Enforcing，保留 8 个单独的 permissive 域**，具体清单见校验报告。

## 实测范围及风险

- 在已解锁的 TB371FC A 槽实测启动、ADB、Windows MTP 文件读回及格式化前的用户 0 解密。三份已知样本与操作前哈希一致。
- 设备使用者随后确认：触控正常，手动执行 Format Data 没有报错，之后能正常进入 Android。此项为实机反馈，没有把它外推为所有 ROM、OTA 或完整卡刷流程的兼容性保证。
- **Format Data 会清空内部存储。** 刷入 Recovery 本身不要求格式化。操作前请把重要数据备份到设备以外；刷回旧版 Recovery 不能找回被擦除的数据。只验证了 `recovery_a`，勿将本文件写入 `boot`、`vendor_boot` 或 `super`。

## 下载校验

文件：`OrangeFox-TB371FC-Android17-recovery-0075.img`，88,645,632 字节。

```text
74ffacdbf5621e998ba2fd9bcde3eb2da643b471a080e6421d0ffd3466f4c02e
```

在下载目录执行 `sha256sum -c OrangeFox-TB371FC-Android17-recovery-0075.img.sha256`，或用 PowerShell 的 `Get-FileHash -Algorithm SHA256` 比对上方摘要。GitHub 自动提供的 Source code 压缩包不是刷机镜像。

## 从源码构建

使用具备 Android 构建依赖、Git、`repo` 和 Python 3.10+ 的 x86-64 Linux 环境，在空目录中执行。`manifest.xml` 固定 419 个项目，`source-lock.json` 记录 23 个项目的累计源码补丁和摘要，不能把它们重复叠加到旧版补丁之上。`build-inputs.json` 中的 `image` 是用于对照的 **0073**；同一文件还固定了联想 `4.19.157-perf+` 内核、DTB、DTBO 和高通组件等构建输入。

```bash
repo init --no-clone-bundle -u https://github.com/Mr-Goodname/tb371fc_orangefox.git \
  -b refs/tags/v0075 -m manifest.xml
repo sync -c --no-clone-bundle --no-tags -j4
PKG="$PWD/.repo/manifests"
python3 -B "$PKG/apply-patches.py" "$PWD"
python3 -B "$PKG/tests/test-build-inputs.py" "$PWD"
CXX=g++ bash "$PKG/tests/run-host.sh" bootable/recovery
CXX=clang++ bash "$PKG/tests/run-host.sh" bootable/recovery
BUILD_NUMBER=0075 BUILD_USERNAME=tb371fc TB371FC_BUILD_JOBS=4 \
  GOMEMLIMIT=11GiB GOGC=70 bash "$PKG/build-recovery.sh" "$PWD"
python3 -B "$PKG/tests/test-rc-inputs.py" "$PWD" --tb371fc-source-inventory
```

目标为 `twrp_TB371FC cp2a user`，Android 17 / SDK 37。产物为 `out/target/product/TB371FC/recovery.img`。首次同步需要上游仍可提供锁定的 Git 对象。不同的构建时间和主机信息会影响重建镜像的哈希；以下是对发布基线的严格对照，出现差异需复核原因。

```bash
# 将 v0073 发布的原始镜像放在 $HOME/Downloads 下
BASE="$HOME/Downloads/OrangeFox-TB371FC-Android17-recovery-0073.img"
python3 -B "$PKG/tests/verify-image.py" "$BASE" --baseline
python3 -B "$PKG/tests/test-image-guards.py" "$(dirname "$BASE")"
python3 -B "$PKG/tests/verify-image.py" out/target/product/TB371FC/recovery.img \
  --control "$BASE" --out out
```

主机测试使用模拟映射和临时目录，不会格式化设备。镜像报告的 `PASS_OFFLINE_ONLY` 仅指主机校验结果，实机反馈单独列在上文。各补丁保留上游版权及许可证；参见 [OrangeFox NOTICE](licenses/OrangeFox-NOTICE)。
