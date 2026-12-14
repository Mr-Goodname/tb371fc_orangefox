# OrangeFox R12.0 · TB371FC · Android 17 · 0076

适用于联想小新 Pad Pro 12.7（2023 骁龙版，`TB371FC` / `spinel`）。这是非官方的独立 Recovery 镜像，仅适用于该机型。

[下载 v0076 镜像和校验文件](https://github.com/Mr-Goodname/tb371fc_orangefox/releases/tag/v0076) · [更新说明](RELEASE-0076.md) · [镜像校验报告](host-validation-0076.json) · [回退到 v0075](https://github.com/Mr-Goodname/tb371fc_orangefox/releases/tag/v0075)

## 0076 更新

- **数字 PIN 解密**。0075 已能挂载 `/data`，但缺少高通 Gatekeeper 服务、实现库以及 VINTF 实例声明。0076 从设备树安装这两份联想原厂组件，通过 hwBinder 注册 `android.hardware.gatekeeper@1.0::IGatekeeper/default`，沿用原有的 PIN 校验和 Keystore2 授权流程。
- **Recovery USB ADB 默认 root**。独立 Recovery 使用旧版 TWRP 的启动配置，普通 `adb shell` 即可获得 root。改动仅作用于该机型的 Recovery，Android 系统的 ADB 配置保持不变。
- **保留 [0075 的 Format Data 修复](RELEASE-0075.md)**。内核、DTB、DTBO、Recovery 主程序、adbd、加密库和 SELinux 策略与 0075 一致。全局 Enforcing，保留原有 8 个 permissive 域。

> **USB 安全提醒**　已解锁的平板在此 Recovery 下，接入 USB 的电脑可能无需系统授权即可取得 root。仅连接可信电脑，解密后尤其要注意保护内部存储。救援结束后请退出 Recovery。

## 实机验证与升级

TB371FC 的 `recovery_a` 启动成功。使用者在平板上输入数字 PIN 后，Recovery 日志显示 `GateKeeper status ok` 和 `User 0 Decrypted Successfully`。用户 0 存储可访问。直接执行 `adb shell id` 返回 `uid=0(root)`，未调用 `adb root` 或 `su`。Windows 能识别 MTP 和 ADB。此次未在另一台电脑上复测，也未重复执行格式化、测试其他锁屏方式或完整 ROM 刷入流程。

升级 Recovery 无需格式化。**Format Data 会清空内部存储**，回退镜像无法恢复已擦除的数据。请事先备份，核对设备、分区与当前槽位，仅将镜像写入对应的独立 Recovery 分区。本次只验证了 A 槽。

## 下载校验

文件 `OrangeFox-TB371FC-Android17-recovery-0076.img`，88,662,016 字节。SHA-256 如下。

```text
a6a9c1c1c1f26ccaafd26b2a1c3c0137a2df5ef6efcae94b7049413944c81712
```

下载 `.img` 和同名 `.img.sha256` 后，在下载目录执行 `sha256sum -c OrangeFox-TB371FC-Android17-recovery-0076.img.sha256`，或用 PowerShell 的 `Get-FileHash -Algorithm SHA256` 比对上述摘要。GitHub 的 Source code 压缩包仅包含源码和构建说明。

## 从源码构建

使用具备 Android 构建依赖、Git、`repo` 和 Python 3.10+ 的 x86-64 Linux 环境，在空目录中执行。`manifest.xml` 固定 419 个项目，`source-lock.json` 记录 23 个项目的累计源码补丁和摘要，不能把它们重复叠加到旧版补丁之上。`build-inputs.json` 中的 `image` 是历史基线 **0073**，0076 的镜像对照使用原版 **0075**。同一文件还固定了联想 `4.19.157-perf+` 内核、DTB、DTBO 和高通组件等构建输入。

```bash
repo init --no-clone-bundle -u https://github.com/Mr-Goodname/tb371fc_orangefox.git \
  -b refs/tags/v0076 -m manifest.xml
repo sync -c --no-clone-bundle --no-tags -j4
PKG="$PWD/.repo/manifests"
python3 -B "$PKG/apply-patches.py" "$PWD"
python3 -B "$PKG/tests/test-build-inputs.py" "$PWD"
CXX=g++ bash "$PKG/tests/run-host.sh" bootable/recovery
CXX=clang++ bash "$PKG/tests/run-host.sh" bootable/recovery
BUILD_NUMBER=0076 BUILD_USERNAME=tb371fc TB371FC_BUILD_JOBS=4 \
  GOMEMLIMIT=11GiB GOGC=70 bash "$PKG/build-recovery.sh" "$PWD"
python3 -B "$PKG/tests/test-rc-inputs.py" "$PWD" --tb371fc-source-inventory
```

目标为 `twrp_TB371FC cp2a user`，Android 17 / SDK 37。产物为 `out/target/product/TB371FC/recovery.img`。首次同步需要上游仍可提供锁定的 Git 对象。不同的构建时间和主机信息会影响重建镜像的哈希。以下是对发布基线的严格对照，出现差异需复核原因。

```bash
# 在 $HOME/Downloads 下准备 v0075 原始镜像。运行负例测试时请额外放入 v0073 和 v0076 的发布镜像。
BASE="$HOME/Downloads/OrangeFox-TB371FC-Android17-recovery-0075.img"
python3 -B "$PKG/tests/test-image-guards.py" "$(dirname "$BASE")"
python3 -B "$PKG/tests/verify-image.py" out/target/product/TB371FC/recovery.img \
  --control "$BASE" --out out
```

主机测试使用模拟映射和临时目录，不会格式化设备。镜像报告的 `PASS_OFFLINE_ONLY` 仅指主机校验结果，实机反馈单独列在上文。各补丁保留上游版权及许可证。参见 [OrangeFox NOTICE](licenses/OrangeFox-NOTICE)。
