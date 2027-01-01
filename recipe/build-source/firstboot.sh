#!/bin/bash
set -euo pipefail
umask 077
ssh-keygen -A
rfkill unblock wifi || true
install -d -m 0755 /var/lib/jetmax-image
touch /var/lib/jetmax-image/initialized