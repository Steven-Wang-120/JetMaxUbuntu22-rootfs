#!/usr/bin/env bash
# 把导出的根文件系统 tar 还原成一个本地容器（只用于查看/解包，不代表能在本机运行 ARM64 程序）。
# 用法: tools/restore-rootfs.sh <tar路径> [容器名]
set -euo pipefail

TAR="${1:-payload/jetmax-rootfs-20261025.tar}"
NAME="${2:-jetmax-rootfs-restored}"

[ -f "$TAR" ] || { echo "找不到 $TAR"; exit 1; }
docker import "$TAR" "${NAME}:local"
docker create --name "$NAME" --platform linux/arm64 "${NAME}:local" /bin/sleep infinity
echo "已创建容器 $NAME（未启动）"
echo "查看文件: docker export $NAME -o rootfs.tar"
echo "删除:     docker rm $NAME && docker rmi ${NAME}:local"
