# Human Operator Profile
- **Default Distro:** Ubuntu 24.04 LTS / RHEL 9
- **Shell Environment:** Bash (`/bin/bash`)
- **Default User Privilege:** Standard user with `sudo` access.

# Authorization Control Gates & Privilege Rules

| Risk Tier | Command Category | Examples | Action Required |
| :--- | :--- | :--- | :--- |
| **Tier 1: Read-Only** | Information & Diagnostics | `df -h`, `free -m`, `ip a`, `uptime`, `ps aux` | Auto-execute / Instant Display |
| **Tier 2: System Modification** | Service & Package Changes | `systemctl restart nginx`, `apt update`, `ufw allow 80` | Prompt Confirmation |
| **Tier 3: High-Risk Destructive** | Disk Formats, Deletions, Reboots | `rm -rf`, `mkfs.ext4`, `dd`, `reboot`, `shutdown` | Requires Explicit Sudo Gate |
