# JetMaxUbuntu22-rootfs

记录 Docker 容器 `jetmax-rootfs-20261025` 里的那套 JetMax（Jetson Nano B00 / Ubuntu 22.04 + ROS 2 Humble）环境复刻快照，以及从原容器重新导出、还原的方法。

## 来源

| 项 | 值 |
| --- | --- |
| 容器名 | `jetmax-rootfs-20261025` |
| 基础镜像 | `ubuntu:22.04` |
| 创建时间 | 2026-10-25T05:48:12Z |
| 启动命令 | `sleep infinity` |
| 运行状态 | Exited (137)，已停止 |
| 挂载 | `D:\Code\JetMaxUbuntu22\port_artifacts\B09\20261025-sdimage` → `/output` |
| 容器层大小 | 1.94 GB（虚拟 2.02 GB） |
| 文件改动 | 61365 条：新增 61203，修改 162 |
| 导出 tar | 1,913,200,640 字节（约 1.8 GB），64717 个条目 |
| tar SHA-256 | `76cb279ff7e1977e9f338aafb20bc58b1a9890792f08c98caced30e60626e97b` |
| 系统版本 | Ubuntu 22.04.5 LTS |
| 已安装 deb 包 | 729 个（见 `snapshot/packages/dpkg-installed.tsv`） |

改动集中在 `/usr/share`（26739）、`/usr/lib`（14414）、`/opt/ros`（13077）、`/usr/include`（3217）、`/var/lib`（2407），是完整的 Ubuntu 22.04 根文件系统加上 ROS 2 Humble，不是只有几个配置文件。

同一个任务还有另一个容器 `jetmax-image-build-20261025`（9.54 GB，带 BSP 与构建层），本仓库只记录 `jetmax-rootfs-20261025`。

## 目录

```
snapshot/                     从容器导出的元数据与脱敏配置
  docker-inspect.json         容器完整 inspect 结果
  docker-diff.txt.gz          docker diff 全量列表（61365 行）
  filelist.txt.gz             导出 tar 的文件清单（64717 行）
  etc/                        os-release、hostname、passwd、group、sshd 与 NetworkManager 配置、sudoers
  packages/dpkg-installed.tsv 已安装包及版本
recipe/                       原 B09 镜像构建用的脚本、命令日志与交付说明
tools/                        重新导出、还原、校验脚本
payload/                      本地存放的 1.8 GB rootfs tar（被 .gitignore 忽略，不进 git）
```

## 关于大文件与凭据

`payload/jetmax-rootfs-20261025.tar` 有 1.8 GB，超出 GitHub 单文件 100 MB 限制，所以没有提交到 git，只保留在本地 `payload/` 目录。要把它放到远端，走 Release 附件（单文件上限 2 GB），不要直接 `git add`。

导出的根文件系统里原本包含 `etc/shadow`、`etc/gshadow` 和 `etc/ssh/ssh_host_*_key`（SSH 主机私钥）。这些文件**没有**放进 `snapshot/`，仓库里的快照是脱敏版本。`recipe/` 里原本写死的 Wi-Fi SSID 也替换成了 `REDACTED_SSID`。本地 `payload/` 里的 tar 仍是原样，不要外传。

## 使用

重新从 Docker 导出（本机已存在该容器时）：

```bash
bash tools/export-rootfs.sh jetmax-rootfs-20261025 payload/jetmax-rootfs-20261025.tar
```

把 tar 还原成容器（需要 Docker，且本机为 x86_64 时只能看文件，不能直接跑 ARM64 用户态程序）：

```bash
bash tools/restore-rootfs.sh payload/jetmax-rootfs-20261025.tar jetmax-rootfs-restored
```

校验本地 tar 是否与快照记录一致：

```bash
bash tools/verify.sh
```

## 已知边界

- 容器是停着的，导出的是文件系统层，不包含运行时进程、内存或 `/output` 挂载卷里的内容。
- B09 交付只做过离线校验（ext4 e2fsck、ARM64 用户态冒烟、离线 SSH 登录、GPT 分区校验），没有在真实 Jetson Nano 上启动过，也没有验证 Wi-Fi、GPU/CSI、GPIO/UART/I2C 和机械臂动作。
- 原 30 GB 备份 `D:\JetMax_Backup\2026-10-09` 未纳入本仓库。

## 许可

AGPL-3.0-or-later，全文见 `LICENSE`。分发或通过网络提供本仓库内容及其修改版时，需按该许可证公开对应源码。
