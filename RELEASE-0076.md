联想小新 Pad Pro 12.7（2023 骁龙版，**TB371FC / spinel**）专用的非官方 OrangeFox R12.0，基于 Android 17。仅包含独立 Recovery。

### 0076 更新

- 修复设置数字 PIN 后，输入正确 PIN 仍无法解密 `/data` 的问题。补齐联想原厂 Gatekeeper 服务、实现库和 VINTF 声明，保留正常的凭据校验。
- 沿用旧版 TWRP 的 Recovery ADB 配置，连接电脑后直接执行 `adb shell` 即可获得 root。Android 系统的 ADB 配置保持不变。
- 保留 0075 的 Format Data 修复、内核和 SELinux 策略。

> **请只连接可信电脑。** 已解锁的平板在此 Recovery 下，接入 USB 的电脑可能无需系统授权即可取得 root。解密后的内部存储也可被访问。

### 实测范围

已在 TB371FC A 槽验证启动、正确数字 PIN 解密、用户 0 存储访问和默认 ADB root。直接执行 `adb shell id` 返回 `uid=0(root)`，SELinux 全局 Enforcing。此次使用同一台电脑验证，未测试其他锁屏类型。

### 下载与回退

下载下方的 `.img` 镜像和 `.img.sha256` 校验文件。升级 Recovery 无需格式化。**Format Data 会清空内部存储**，刷回 [v0075](https://github.com/Mr-Goodname/tb371fc_orangefox/releases/tag/v0075) 无法恢复已擦除的数据。

- `OrangeFox-TB371FC-Android17-recovery-0076.img`（88,662,016 字节）
- SHA-256 `a6a9c1c1c1f26ccaafd26b2a1c3c0137a2df5ef6efcae94b7049413944c81712`
