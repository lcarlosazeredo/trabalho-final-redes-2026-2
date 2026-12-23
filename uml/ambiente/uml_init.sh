#!/bin/bash
# init (PID 1) do kernel UML: monta o basico, roda o comando pedido e desliga.
# O comando vem em /tmp/uml/cmd_<id>.sh (escrito pelo rodar_uml.sh no host).
export PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
export SHELL=/bin/bash HOME=/root LANG=C.UTF-8
mount -t proc proc /proc
mount -t sysfs sys /sys
mount -t tmpfs tmpfs /run
mkdir -p /run/netns /var/run/netns
mount -t tmpfs tmpfs /dev/shm 2>/dev/null
ip link set lo up
CMD=$(sed -n 's/.*uml_cmd=\([^ ]*\).*/\1/p' /proc/cmdline)
bash "$CMD" > "${CMD%.sh}.log" 2>&1
echo "rc=$?" > "${CMD%.sh}.rc"
sync
echo o > /proc/sysrq-trigger
poweroff -f
