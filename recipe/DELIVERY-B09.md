# JetMax 原版 Jetson Nano B00：Ubuntu 22.04 + ROS 2 Humble SD 镜像

本次实际生成的系统镜像为 jetmax-nano-b00-ubuntu22.04-humble-20261025.img。压缩副本为同名 .img.xz，SHA256SUMS.txt 保存两者的校验值。原始镜像精确长度为 5,178,916,864 字节；8 GB 卡理论上能容纳镜像，建议使用 16 GB 或更大的卡，为后续软件和日志留出空间。

本次只创建和离线检查文件，没有访问或写入任何物理 SD 卡，也没有进行机械臂运动、GPIO、PWM 或 UART 舵机测试。此交付不包含自动刷盘命令。实际刷卡前必须另行识别并确认目标设备。

## 已配置

- 目标：原版 Jetson Nano / Tegra210，Nano 开发套件 B00，NVIDIA revision 300。
- Ubuntu 22.04 ARM64，Python 3.10，原生 ROS 2 Humble ROS Base。
- L4T 32.7.6，内核 4.9.337-tegra；保留 NVIDIA 的 Nano 专用启动分区、内核、DTB 和 BSP，不使用通用 Ubuntu 或 Orin 镜像。
- 主机名 jetmax-nano，用户 jetmax，无首次开机交互向导。
- Wi-Fi REDACTED_SSID，使用本会话用户提供的凭据，NetworkManager 持续自动重连，不绑定 wlan0 等接口名。
- Intel 8265 驱动、Ubuntu 公共固件，以及原备份已成功使用的 iwlwifi-8265-22.ucode 回退固件。
- 以太网 DHCP、mDNS、自动校时。
- SSH 公钥登录，密码登录和 root 远程登录关闭。只写入本机 id_ed25519.pub，没有复制任何用户私钥。
- jetmax 可以免密码 sudo。SSH 主机密钥在每张卡首次启动时生成，镜像不共享主机私钥。
- 首次在目标 SD 启动时扩大 APP 文件系统；该脚本未在制作主机上执行。
- 不安装、不启用机械臂控制应用或原厂自动运行服务，不自动回零。

## 登录

在本机 PowerShell 中，卡在 Nano 上启动并连接网络后：

    ssh -i "$env:USERPROFILE\.ssh\id_ed25519" jetmax@jetmax-nano.local

若当前网络无法解析 .local，使用路由器 DHCP 列表中的设备 IP 替换主机名。无需首次开机设置账户、输入 Wi-Fi 或更改初始密码。

公钥指纹：SHA256:OzK8A5fNrS/awCeRNe7JBT95r9XCV7bY0SIqtJJyqSk。

## 已实际完成的离线验证

- ARM64 容器实际运行返回 aarch64、arm64 和 Ubuntu 22.04.5。
- BSP 安装完成；dpkg --audit 无输出。
- 在同一目标文件系统中实际启动 SSH，临时验证公钥登录 jetmax、sudo、Python 3.10 和 rclpy 导入成功。临时验证密钥已移除，用户公钥保持原值。
- GPT 主/备头及分区数组 CRC；14 个分区的编号、名称和尺寸；实际签名启动载荷逐字节匹配。
- APP ext4 全量只读 e2fsck；系统版本、AArch64 Python ELF、ROS/SSH/NM/内核包状态。
- Wi-Fi 凭据派生值、自动重连参数及文件权限，SSH 公钥及权限，首次启动服务链接、独立主机密钥设置。
- 压缩文件完整性和 SHA-256 见最终校验记录。

## 尚未验证的边界

设备不在现场，没有在 Nano 上实际启动。当前 QSPI 版本未读取；R32.7.6 镜像与当前固件组合不能冒称真机启动已通过。实际 Wi-Fi/SSH 连通、GPU/CSI、GPIO/UART/I2C 和机械臂控制均未作真机验收。

板型、约 4 GB 内存及 Intel 8265 无线卡来自原卡备份的历史设备树和内核日志，不代替当前实物检查。原 32 GB 全盘镜像保持原位置且只读；其历史哈希没有在本次重新计算。

## 证据与来源

- offline-validation.json：最终镜像检查结果。
- evidence/offline-ssh-login.txt：隔离 SSH 功能验证。
- evidence/final-e2fsck.txt：最终 ext4 检查。
- evidence/signed-flash.xml：本次 NVIDIA 签名分区清单。
- target_plan.json：板型、来源、固定版本和已知边界。
- build-source/、vendor-originals/、vendor-patched/：本次源代码与补丁。
- 各阶段 .log 和 attempt*.log 保留实际成功和失败过程。

构建参考：https://github.com/pythops/jetson-image ，固定提交 d7c407e314f669432118d9b5a621ecd4ba649d61。
BSP 来源：https://developer.nvidia.com/embedded/linux-tegra-r3276 。
ROS 2 官方说明：https://github.com/ros2/ros2_documentation/blob/humble/source/Installation/Ubuntu-Install-Debs.rst 。

镜像中已保存 Wi-Fi 凭据及管理员公钥，应作为本设备的私有交付物保存。