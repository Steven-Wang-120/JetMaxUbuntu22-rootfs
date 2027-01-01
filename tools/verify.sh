#!/usr/bin/env bash
# 校验本地 payload tar 与快照记录是否一致。
set -euo pipefail

TAR="payload/jetmax-rootfs-20261025.tar"
EXPECTED_SIZE=1913200640
EXPECTED_SHA="76cb279ff7e1977e9f338aafb20bc58b1a9890792f08c98caced30e60626e97b"

[ -f "$TAR" ] || { echo "缺少 $TAR（该文件被 .gitignore 忽略，需要本地导出或从 Release 下载）"; exit 1; }

SIZE=$(stat -c %s "$TAR")
[ "$SIZE" = "$EXPECTED_SIZE" ] || { echo "大小不符: 期望 $EXPECTED_SIZE, 实际 $SIZE"; exit 1; }

SHA=$(sha256sum "$TAR" | awk '{print $1}')
[ "$SHA" = "$EXPECTED_SHA" ] || { echo "SHA-256 不符: 期望 $EXPECTED_SHA, 实际 $SHA"; exit 1; }

echo "OK: 大小 $SIZE 字节, SHA-256 $SHA"
