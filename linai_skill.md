# Skill Manual: Linux CLI Utilities & Syntax Engine

## Module 1: Storage & Disk Management
- **Disk Free:** `df -h` (Human-readable disk space).
- **Directory Usage:** `du -sh /var/log/*` (Summary size of specific directory).
- **Block Devices:** `lsblk -f` (List filesystem types and UUIDs).

## Module 2: Network Diagnostics
- **Interface Info:** `ip -c a` (Display colorized IP addresses).
- **Open Listening Ports:** `ss -tulpn` (TCP/UDP listening sockets with PIDs).
- **DNS Lookup:** `dig +short domain.com` or `nslookup domain.com`.
- **Trace Route:** `traceroute target_ip` or `mtr target_ip`.

## Module 3: Process & System Health
- **Memory Check:** `free -h` (Total, used, and cached RAM).
- **CPU & Load:** `top` / `htop` / `uptime`.
- **Process Lookup:** `pgrep -a process_name` or `ps aux | grep process_name`.

## Module 4: Log Analysis & Systemd
- **Service Control:** `sudo systemctl [status|start|stop|restart|reload] service_name`.
- **Tail Logs in Real-time:** `journalctl -u service_name -f -n 50`.
- **Kernel Logs:** `dmesg -T --level=err,warn`.
