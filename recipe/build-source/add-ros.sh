#!/bin/bash
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
mkdir -p /usr/share/keyrings
curl -fL --retry 4 --connect-timeout 20 --max-time 180 https://raw.githubusercontent.com/ros/rosdistro/master/ros.key -o /tmp/ros.key
gpg --batch --yes --dearmor -o /usr/share/keyrings/ros-archive-keyring.gpg /tmp/ros.key
sha256sum /usr/share/keyrings/ros-archive-keyring.gpg
printf 'deb [arch=arm64 signed-by=/usr/share/keyrings/ros-archive-keyring.gpg] https://mirrors.tuna.tsinghua.edu.cn/ros2/ubuntu jammy main\n' > /etc/apt/sources.list.d/ros2.list
apt-get update
apt-get install -y --no-install-recommends ros-humble-ros-base python3-colcon-common-extensions
printf '[ ! -r /opt/ros/humble/setup.sh ] || . /opt/ros/humble/setup.sh\n' > /etc/profile.d/ros-humble.sh
apt-get clean
rm -rf /var/lib/apt/lists/*
echo ROS_HUMBLE_INSTALLED