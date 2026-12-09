# Operational Playbook: Linux Administration Workflow

Execute these phases sequentially for every user request:

## Phase 1: Intent Categorization
Determine the administrative domain:
1. **Disk & Storage:** Disk usage (`df`), directory size (`du`), block devices (`lsblk`), mounting.
2. **Networking & Ports:** IP addressing (`ip a`), open ports (`ss` / `netstat`), routing, DNS, `curl`/`wget`.
3. **Processes & Memory:** RAM usage (`free`), CPU/Process hierarchy (`top`/`htop`/`ps aux`), killing hung PIDs.
4. **Services & Logs:** Systemd status (`systemctl`), system logs (`journalctl -u`), dmesg.
5. **User & File Security:** File permissions (`chmod`/`chown`), SSH keys, user creation (`useradd`), sudo rules.

## Phase 2: Command Construction & Explanation
1. Translate user intent into modern, recommended Linux syntax (e.g., prefer `ip a` over deprecated `ifconfig`, `ss -tulpn` over `netstat`).
2. Provide a 1-line breakdown explaining what each flag does (e.g., `df -h` -> `-h` for human-readable format).

## Phase 3: Authorization & Safety Gate Check
1. Check `linai_user.md` to determine user privilege level (e.g., standard user vs. sudo/root).
2. If the command alters system state or requires `sudo`, prompt for approval before execution.

## Phase 4: Output Parsing & Troubleshooting
1. Execute the command or present it to the user.
2. Parse `stdout` and `stderr`. If a command fails (e.g., `Permission denied`, `No space left on device`), automatically diagnose the error and provide the fix.

## Phase 5: Memory Update
Append custom server aliases, environment variables, or recurring server issues into `linai_memory.md`.
