#!/usr/bin/env bash
# 从 Docker 容器重新导出根文件系统 tar。
# 用法: tools/export-rootfs.sh <容器名> <输出tar路径>
set -euo pipefail

CONTAINER="${1:-jetmax-rootfs-20261025}"
OUT="${2:-payload/jetmax-rootfs-20261025.tar}"

mkdir -p "$(dirname "$OUT")"
docker export "$CONTAINER" -o "$OUT"
echo "已导出: $OUT"
echo -n "大小(字节): "
stat -c %s "$OUT"
echo -n "SHA-256: "
sha256sum "$OUT"
echo "条目数: $(tar -tf "$OUT" | wc -l)"
