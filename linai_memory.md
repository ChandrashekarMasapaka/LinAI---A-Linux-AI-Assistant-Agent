# LinAI Session Memory & Server Context

## Discovered System Context
- **Hostname:** `prod-web-server-01`
- **Primary IP:** `192.168.1.50/24`
- **Active Web Server:** Nginx (`systemctl status nginx`)
- **Main Storage Mount:** `/dev/sda1` mounted on `/` (85% full as of last check)

## Frequently Used Custom Snippets & Commands
- **Find Files > 100MB:** `find / -type f -size +100M -exec ls -lh {} \;`
- **Check Top 5 Memory-Consuming Processes:** `ps aux --sort=-%mem | head -n 6`
- **Check Failed Systemd Services:** `systemctl --failed`



[2026-12-09 19:50:41] Answered query: 'hi'

[2026-12-09 19:51:35] Answered query: 'May i know who are you?'

[2026-12-09 19:53:33] Executed [LOCAL HOST MACHINE]: 'ip a' -> Result: 'Your machine's public IP is 192.168.1.17. Other addresses are on your local network.'
