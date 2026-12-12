适用于联想小新 Pad Pro 12.7（2023 骁龙版，**TB371FC / spinel**）的非官方 OrangeFox R12.0，基于 Android 17。仅包含 Recovery，不是完整 ROM。

### 相比 0073

- 修复解密后执行 **Format Data** 时 `userdata` 映射仍占用原始分区，导致 F2FS 报 `Error: In use by the system!` 的问题。
- 格式化前核验映射归属、卸载和独占访问；成功后只清理对应的 userdata 加密目录，不擦除整个 Metadata 分区。失败会返回真实状态。
- 修正增量构建时解密启动脚本和 vendor 版本信息不一致的问题。保留 0073 的内核、启动脚本、加密库和完整 SELinux 策略，包括原有 8 个 permissive 域。

### 实机结果

TB371FC A 槽已验证 Recovery 启动、ADB、Windows MTP 文件读取和用户 0 解密。设备使用者确认触控正常，手动 Format Data 无报错，随后 Android 正常开机。未验证所有 ROM、OTA 和完整卡刷组合。

### 下载与校验

请下载附件中的 `.img` 和 `.img.sha256`，不要把 GitHub 自动生成的源码压缩包当成刷机包。

- `OrangeFox-TB371FC-Android17-recovery-0075.img`（88,645,632 字节）
- SHA-256：`74ffacdbf5621e998ba2fd9bcde3eb2da643b471a080e6421d0ffd3466f4c02e`

**Format Data 会清空内部存储。** 单独升级 Recovery 不需要格式化。请事先在设备外备份数据并核对机型、槽位和哈希。回退 [v0073](https://github.com/Mr-Goodname/tb371fc_orangefox/releases/tag/v0073) 不能恢复已经擦除的数据。
