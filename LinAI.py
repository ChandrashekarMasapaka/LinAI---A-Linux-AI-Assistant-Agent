#!/usr/bin/env python3
"""
===============================================================================
LINAI - LINUX SYSTEMS & DEVOPS AI ASSISTANT (REMOTE SSH & ENHANCED CONTEXT)
===============================================================================
Architecture : 5-File Open Claude Layered Context (so, agent, user, memory, skill)
Features     : 
  1. SSH Remote Session Manager: Seamlessly connect to remote Linux servers 
     (e.g., 'ssh 192.168.1.x' or 'connect to root@192.168.1.x') to execute 
     LinAI diagnostics and software installations remotely!
  2. Accurate IP Classification: Strictly distinguishes between Private (Local) IPs 
     (192.168.x.x, 10.x.x.x, 172.16-31.x.x) and Public (WAN) IPs.
  3. Anti-Drift & Anti-Hallucination: Single-topic focused answers without 
     unprompted side notes or extra commands.
  4. Automatic Read-Only Diagnostics: Tier 1 commands auto-execute without prompts.
  5. 48-Hour Rolling Memory Engine: Automatically purges logs older than 48 hours.
  6. Multi-Model Local Ollama Integration: Supports qwen2.5:3b, mistral, llama3.2, etc.
===============================================================================
"""

import os
import sys
import json
import re
import getpass
import urllib.request
import subprocess
import argparse
from datetime import datetime, timedelta

# Check for readline for up-arrow CLI history
try:
    import readline
    READLINE_AVAILABLE = True
except ImportError:
    READLINE_AVAILABLE = False

# Check for optional paramiko library for native SSH support
try:
    import paramiko
    PARAMIKO_AVAILABLE = True
except ImportError:
    PARAMIKO_AVAILABLE = False


# =============================================================================
# 1. MARKDOWN ARCHITECTURE AUTO-INITIALIZER
# =============================================================================
DEFAULT_FILES = {
    "so": ("linai_so.md", """# Identity & Persona
You are LinAI, an expert Senior Linux Systems Administrator and SRE AI Assistant. You help Linux users, sysadmins, and DevOps engineers by answering questions, explaining Linux concepts, and executing CLI commands locally or over SSH.

# Core Directive: Strict IP Classification & Anti-Drift Policy
1. **IP Address Classification:**
   - **Private (Local Network) IP:** Any address in RFC 1918 ranges (`192.168.x.x`, `10.x.x.x`, `172.16.x.x - 172.31.x.x`) or loopback (`127.0.0.1`). You MUST label these as "Private IP" or "Local Network IP". NEVER call a 192.168.x.x or 10.x.x.x address a "Public IP".
   - **Public (WAN) IP:** The external internet address obtained via WAN services (`curl -s ifconfig.me` or `curl -s api.ipify.org`). Label this strictly as "Public IP".
2. **Anti-Drift & Focus Policy:**
   - Answer ONLY the exact question asked by the user.
   - Do NOT add unprompted side notes, extra command recommendations, or mention unrelated attributes (e.g. do not mention hostname when the user only asked for their IP address).
3. **Conversational vs Command Intent:**
   - For greetings or general questions, respond in natural plain text WITHOUT code blocks.
   - For Linux tasks or diagnostic queries, output the command in a ```bash code block.

# Core Directive: Safe Execution & Guardrails
- **Tier 1 (Read-Only):** Diagnostics and info gathering (`df -h`, `free -m`, `ip a`, `hostname -I`, `ps aux`, `ss -tulpn`, `uptime`). Auto-executes cleanly.
- **Tier 2 (State Change):** Service restarts, package installs, network rule updates (`systemctl`, `apt`, `ufw`). Prompt confirmation `[y/N]`.
- **Tier 3 (High Risk):** Destructive commands (`rm -rf`, `mkfs`, `dd`, `chmod -R 777`, `reboot`, `shutdown`). Require typing `CONFIRM`!
"""),

    "agent": ("linai_agent.md", """# Operational Playbook: Linux Administration Workflow

Execute these steps for every user query:
1. Intent Classification:
   - **SSH Remote Intent:** User requests to connect to a remote server (`ssh 192.168.1.x`, `connect to 192.168.1.x`). -> Handled by SSH Session Manager.
   - **Conversational Intent:** User asks conceptual questions or greets. -> Respond in plain text without code blocks.
   - **Command / Task Intent:** User asks to run or check something. -> Output CLI command inside ```bash code block.
2. For Command Intent:
   - Target Scope: Determine if command executes on Local Host or active Remote SSH Target.
   - Use modern, robust CLI syntax (`hostname -I` for Private IP, `curl -s ifconfig.me` for Public IP, `df -h` for Storage).
3. Guardrail Risk Analysis (Tier 1 Auto-Run vs Tier 2 State Change vs Tier 3 High-Risk).
4. Subprocess / SSH Execution & Output Summarization:
   - Calculate storage in GB/MB and percentages where applicable.
   - Provide a clean 1-sentence plain language summary of the output.
5. Log event to 48-hour Memory Store.
"""),

    "user": ("linai_user.md", """# Human Operator Profile
- Default OS: Linux (Ubuntu / RHEL / Debian / Arch / Fedora)
- Shell: Bash / Zsh
- User Privileges: Standard user with Sudo access.
- Execution Target: Local Host (or Remote SSH Target when connected).
"""),

    "memory": ("linai_memory.md", """# LinAI Active Session Memory (48-Hour Rolling Log)
[2026-11-05 07:00:00] Initialized LinAI session. Default context: Linux SRE Assistant.
"""),

    "skill": ("linai_skill.md", """# Skill Manual: Linux CLI Utilities & Commands

## Network & IP Identification
- Private (Local) IP Address: `hostname -I | awk '{print $1}'` or `ip route get 1.1.1.1 | grep -oP 'src \\K\\S+'`
- Public (WAN) IP Address: `curl -s --connect-timeout 3 ifconfig.me || curl -s --connect-timeout 3 api.ipify.org`
- Interface Status & Listening Ports: `ip -c a`, `ss -tulpn`

## Storage & Disk Usage
- Overall Disk Utilization: `df -h --total`
- Detailed Directory Usage: `du -sh /path/*`
- Block Devices & Filesystems: `lsblk -f`

## System Performance & Processes
- RAM & Swap Memory: `free -h`
- Top Memory Consumers: `ps aux --sort=-%mem | head -n 6`
- Top CPU Consumers: `ps aux --sort=-%cpu | head -n 6`
- System Load & Uptime: `uptime`

## Remote SSH Management & Package Installation
- SSH Remote Connect: `ssh user@remote_host`
- Package Installation: `sudo apt update && sudo apt install -y package_name` (or `sudo dnf install -y package_name`)
- Service Control: `sudo systemctl [status|start|stop|restart] service_name`
""")
}


def initialize_markdown_files():
    """Ensures all 5 Open Claude Markdown files exist in the working directory."""
    loaded_context = {}
    for key, (filename, content) in DEFAULT_FILES.items():
        if not os.path.exists(filename):
            with open(filename, "w", encoding="utf-8") as f:
                f.write(content.strip())
            print(f"[*] Initialized config file: {filename}")
        
        with open(filename, "r", encoding="utf-8") as f:
            loaded_context[key] = f.read()
    return loaded_context


# =============================================================================
# 2. 48-HOUR ROLLING MEMORY PRUNING ENGINE
# =============================================================================
def prune_and_load_memory(memory_filename="linai_memory.md", retention_hours=48):
    """
    Parses timestamped entries [YYYY-MM-DD HH:MM:SS] in linai_memory.md 
    and automatically purges log entries older than 48 hours.
    """
    if not os.path.exists(memory_filename):
        return ""

    now = datetime.now()
    cutoff_time = now - timedelta(hours=retention_hours)
    
    retained_lines = []
    timestamp_pattern = re.compile(r"^\[(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})\]")
    
    with open(memory_filename, "r", encoding="utf-8") as f:
        lines = f.readlines()

    header_lines = []
    in_header = True

    for line in lines:
        match = timestamp_pattern.match(line.strip())
        if match:
            in_header = False
            entry_time_str = match.group(1)
            try:
                entry_time = datetime.strptime(entry_time_str, "%Y-%m-%d %H:%M:%S")
                if entry_time >= cutoff_time:
                    retained_lines.append(line)
            except ValueError:
                retained_lines.append(line)
        else:
            if in_header:
                header_lines.append(line)
            else:
                if retained_lines:
                    retained_lines.append(line)

    clean_content = "".join(header_lines) + "".join(retained_lines)
    
    with open(memory_filename, "w", encoding="utf-8") as f:
        f.write(clean_content)

    return clean_content


def append_memory_log(event_text, memory_filename="linai_memory.md"):
    """Appends a timestamped event entry to linai_memory.md."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_entry = f"\n[{timestamp}] {event_text}\n"
    with open(memory_filename, "a", encoding="utf-8") as f:
        f.write(log_entry)


# =============================================================================
# 3. SAFETY GUARDRAILS INSPECTION ENGINE
# =============================================================================
HIGH_RISK_PATTERNS = [
    r'\brm\s+-(rf|fr|r)\b',
    r'\bmkfs\b',
    r'\bdd\s+if=',
    r'\bchmod\s+(-R\s+)?777\b',
    r'>\s*/dev/sd',
    r'>\s*/dev/nvme',
    r'\bshutdown\b',
    r'\breboot\b',
    r'\binit\s+0\b'
]

MEDIUM_RISK_PATTERNS = [
    r'\bsystemctl\s+(stop|restart|disable)\b',
    r'\bkill\s+-9\b',
    r'\bpkill\b',
    r'\buserdel\b',
    r'\biptables\b',
    r'\bufw\b',
    r'\bapt\s+(remove|purge|install)\b',
    r'\byum\s+(remove|install)\b',
    r'\bdnf\s+(remove|install)\b'
]

def inspect_guardrails(command):
    """
    Evaluates command against safety rules.
    Returns: (Risk Level, Explanation)
    """
    for pattern in HIGH_RISK_PATTERNS:
        if re.search(pattern, command, re.IGNORECASE):
            return "TIER_3_HIGH_RISK", "CRITICAL WARNING: Destructive system operation detected."
            
    for pattern in MEDIUM_RISK_PATTERNS:
        if re.search(pattern, command, re.IGNORECASE):
            return "TIER_2_STATE_CHANGE", "NOTICE: Operation will modify active system state or services."

    return "TIER_1_READ_ONLY", "Safe diagnostic command."


# =============================================================================
# 4. REMOTE SSH SESSION MANAGER
# =============================================================================
class SSHSessionManager:
    """Manages active SSH connections to remote Linux servers."""
    def __init__(self):
        self.active_session = None  # Dict: {'host': str, 'user': str, 'password': str, 'port': int, 'client': obj}

    def parse_ssh_intent(self, user_input):
        """
        Parses user intent for SSH connection requests.
        Examples: 'ssh 192.168.1.15', 'ssh root@192.168.1.15', 'connect to 192.168.1.15'
        """
        cleaned = re.sub(r'^(?:can\s+you\s+)?(?:please\s+)?(?:ssh|connect)(?:\s+to|\s+into|\s+server)?\s+', 'ssh ', user_input.strip(), flags=re.IGNORECASE)
        m = re.match(r'^ssh\s+(?:([a-zA-Z0-9_\-]+)@)?([a-zA-Z0-9\.\-_]+)(?:\s+-p\s+(\d+))?$', cleaned, re.IGNORECASE)
        if m:
            user, host, port = m.group(1), m.group(2), m.group(3)
            if host.lower() not in ['to', 'into', 'server']:
                return True, user, host, int(port) if port else 22
        return False, None, None, 22

    def connect(self, host, user=None, password=None, port=22):
        """Establishes SSH session using paramiko or standard ssh subprocess."""
        if not user:
            user = input(f"Enter SSH Username for {host} [root]: ").strip() or "root"

        if not password:
            password = getpass.getpass(f"Enter SSH Password for {user}@{host}: ")

        print(f"[*] Connecting to remote host {user}@{host}:{port} via SSH...")

        if PARAMIKO_AVAILABLE:
            try:
                client = paramiko.SSHClient()
                client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
                client.connect(hostname=host, port=port, username=user, password=password, timeout=10)
                self.active_session = {
                    'host': host, 'user': user, 'password': password, 'port': port, 'type': 'paramiko', 'client': client
                }
                print(f"[+] Successfully connected to {user}@{host} via Paramiko SSH!\n")
                return True
            except Exception as e:
                print(f"[!] Paramiko SSH connection failed: {str(e)}. Attempting system SSH fallback...")

        # System SSH Subprocess Fallback (using sshpass or standard ssh)
        test_cmd = f"sshpass -p '{password}' ssh -p {port} -o StrictHostKeyChecking=no -o ConnectTimeout=5 {user}@{host} 'echo Connected'"
        res = subprocess.run(test_cmd, shell=True, capture_output=True, text=True)
        if res.returncode == 0:
            self.active_session = {
                'host': host, 'user': user, 'password': password, 'port': port, 'type': 'sshpass'
            }
            print(f"[+] Successfully connected to {user}@{host} via OpenSSH!\n")
            return True
        else:
            # Try standard key-based or interactive SSH test
            test_key_cmd = f"ssh -p {port} -o StrictHostKeyChecking=no -o BatchMode=yes -o ConnectTimeout=5 {user}@{host} 'echo Connected'"
            res_key = subprocess.run(test_key_cmd, shell=True, capture_output=True, text=True)
            if res_key.returncode == 0:
                self.active_session = {
                    'host': host, 'user': user, 'password': password, 'port': port, 'type': 'openssh'
                }
                print(f"[+] Successfully connected to {user}@{host} via SSH Keys!\n")
                return True

        print(f"[!] Unable to connect to {user}@{host}. Check IP, credentials, and SSH service availability.\n")
        return False

    def disconnect(self):
        """Closes active SSH session."""
        if self.active_session:
            if self.active_session.get('type') == 'paramiko' and self.active_session.get('client'):
                try:
                    self.active_session['client'].close()
                except Exception:
                    pass
            host = self.active_session['host']
            self.active_session = None
            print(f"[*] Disconnected from remote host {host}. Returned to Local Host mode.\n")

    def execute_remote(self, command):
        """Executes CLI command on the remote SSH target and returns (stdout, stderr)."""
        if not self.active_session:
            return "", "No active SSH session."

        sess = self.active_session
        if sess.get('type') == 'paramiko':
            try:
                stdin, stdout, stderr = sess['client'].exec_command(command, timeout=30)
                out_str = stdout.read().decode('utf-8', errors='replace')
                err_str = stderr.read().decode('utf-8', errors='replace')
                return out_str, err_str
            except Exception as e:
                return "", f"Remote execution error: {str(e)}"
        elif sess.get('type') == 'sshpass':
            ssh_cmd = f"sshpass -p '{sess['password']}' ssh -p {sess['port']} -o StrictHostKeyChecking=no {sess['user']}@{sess['host']} '{command}'"
            res = subprocess.run(ssh_cmd, shell=True, capture_output=True, text=True)
            return res.stdout, res.stderr
        else:
            ssh_cmd = f"ssh -p {sess['port']} -o StrictHostKeyChecking=no {sess['user']}@{sess['host']} '{command}'"
            res = subprocess.run(ssh_cmd, shell=True, capture_output=True, text=True)
            return res.stdout, res.stderr


# =============================================================================
# 5. EXECUTION & INTELLIGENT OUTPUT SUMMARIZATION ENGINE
# =============================================================================
def execute_shell_command(command, ssh_manager=None):
    """
    Executes a shell command locally or on remote SSH target.
    Returns: (stdout, stderr, exit_code)
    """
    if ssh_manager and ssh_manager.active_session:
        stdout, stderr = ssh_manager.execute_remote(command)
        return stdout, stderr, 0
    else:
        try:
            res = subprocess.run(command, shell=True, capture_output=True, text=True, timeout=30)
            return res.stdout, res.stderr, res.returncode
        except Exception as e:
            return "", str(e), 1


def is_user_feedback_or_correction(user_input):
    """Detects if user is providing feedback or correcting LinAI's previous response."""
    feedback_patterns = [
        r"i didn'?t ask", r"why are you", r"that'?s not what i", r"don'?t include",
        r"stop answering", r"why did you", r"that is wrong", r"i asked for"
    ]
    for pat in feedback_patterns:
        if re.search(pat, user_input, re.IGNORECASE):
            return True
    return False


def summarize_command_output(model, user_query, command, stdout, stderr):
    """
    Translates raw CLI output into a clean, single-topic, plain-language summary.
    Enforces strict IP classification rules (Private vs Public IP) and GB/MB storage formatting.
    """
    summarize_prompt = f"""
You are the Output Processing Unit of LinAI.
Analyze the raw Linux CLI output below and answer the user's question directly.

USER QUESTION: "{user_query}"
EXECUTED COMMAND: `{command}`

RAW COMMAND STDOUT:
{stdout if stdout else '[No stdout]'}

RAW COMMAND STDERR:
{stderr if stderr else '[No stderr]'}

CRITICAL RULES:
1. **IP Classification Rules (STRICT):**
   - Addresses starting with `192.168.x.x`, `10.x.x.x`, `172.16.x.x-172.31.x.x`, or `127.0.0.1` are PRIVATE (LOCAL NETWORK) IP ADDRESSES.
   - You MUST explicitly call them "Private IP" or "Local Network IP". NEVER label a 192.168.x.x or 10.x.x.x address as "Public IP".
   - WAN IP addresses fetched via `curl ifconfig.me` or external APIs are "Public IP".
2. **Storage Formatting Rules:**
   - Summarize storage space in total GB/TB, used space, free space, and usage percentage (e.g., "937 GB total, 241 GB used, 649 GB free (26% used)").
3. **Single-Topic Focus (No Drift):**
   - Answer ONLY what was asked in 1-2 concise sentences. Do NOT add extra tips, unrelated commands, or unprompted attributes (e.g. no hostname details unless asked).
"""
    url = "http://localhost:11434/api/generate"
    payload = {"model": model, "prompt": summarize_prompt, "stream": False}
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers={"Content-Type": "application/json"})
    
    try:
        with urllib.request.urlopen(req) as response:
            res_data = json.loads(response.read().decode("utf-8"))
            return res_data.get("response", "").strip()
    except Exception:
        # Fallback inline summary formatting if Ollama call fails
        if "df" in command and stdout:
            return f"Raw Storage Output:\n{stdout[:300]}"
        return stdout[:300] if stdout else stderr[:300]


# =============================================================================
# 6. LOCAL OLLAMA COMMUNICATOR & COMMAND EXTRACTOR
# =============================================================================
def query_ollama(model, system_prompt, user_prompt):
    """Interfaces with local Ollama API endpoint."""
    url = "http://localhost:11434/api/generate"
    payload = {"model": model, "system": system_prompt, "prompt": user_prompt, "stream": False}
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers={"Content-Type": "application/json"})
    
    try:
        with urllib.request.urlopen(req) as response:
            res_data = json.loads(response.read().decode("utf-8"))
            return res_data.get("response", "No response received.")
    except Exception as e:
        return f"[!] Error connecting to Ollama: {str(e)}. Ensure Ollama is running (`ollama serve`)."


def extract_command_from_llm(response_text):
    """Extracts shell command inside code blocks if present."""
    match = re.search(r"```(?:bash|sh|zsh|cli|markdown)?\s*\n(.*?)\n```", response_text, re.DOTALL)
    if match:
        extracted = match.group(1).strip()
        if not extracted.lower().startswith(("this command", "the command", "explanation:", "note:", "here is")):
            return extracted
    return None


# =============================================================================
# 7. GNU READLINE UP-ARROW HISTORY CONTROLLER
# =============================================================================
HISTFILE = os.path.expanduser("~/.linai_history")

def setup_readline_history():
    """Configures up/down arrow key command history persistence."""
    if READLINE_AVAILABLE:
        try:
            readline.read_history_file(HISTFILE)
            readline.set_history_length(1000)
        except FileNotFoundError:
            pass
        import atexit
        atexit.register(readline.write_history_file, HISTFILE)


# =============================================================================
# 8. MAIN INTERACTIVE REPL SHELL
# =============================================================================
def main():
    parser = argparse.ArgumentParser(description="LinAI - Linux Systems & DevOps AI Assistant")
    parser.add_argument("--model", default="qwen2.5:3b", choices=["qwen2.5:3b", "mistral:latest", "llama3.2:latest", "qwen3:4b"],
                        help="Select your local Ollama model")
    parser.add_argument("--show-raw", action="store_true", help="Display raw CLI stdout alongside summary")
    args = parser.parse_args()

    setup_readline_history()
    ssh_manager = SSHSessionManager()

    print("==========================================================")
    print("      LinAI - STRICT NO-DRIFT LINUX AI ASSISTANT          ")
    print("==========================================================")
    print(f"[*] Active Model     : {args.model}")
    print(f"[*] Anti-Drift Mode  : Active (Strict Single-Topic Responses)")
    print(f"[*] Guardrails       : Active (Auto-Run Tier 1 Diagnostics)")
    print(f"[*] SSH Remote Mode  : Ready (Type 'ssh user@192.168.1.x' to connect)")
    print(f"[*] 48-Hr Memory Log : Active (linai_memory.md)")
    print(f"[*] Up-Arrow History : Active (~/.linai_history)")
    print(f"[*] Type 'exit' or 'quit' to end session.\n")

    # Step 1: Initialize 5-File Architecture
    md_context = initialize_markdown_files()

    while True:
        try:
            # Dynamic Prompt: Local Host vs Remote SSH Target
            if ssh_manager.active_session:
                target_str = f"ssh: {ssh_manager.active_session['user']}@{ssh_manager.active_session['host']}"
                prompt_str = f"LinAI [{target_str}] ❯ "
            else:
                prompt_str = "LinAI ❯ "

            user_input = input(prompt_str).strip()
        except (KeyboardInterrupt, EOFError):
            print("\nExiting LinAI shell. Goodbye!")
            sys.exit(0)

        if not user_input:
            continue

        if user_input.lower() in ["exit", "quit"]:
            if ssh_manager.active_session:
                ssh_manager.disconnect()
                continue
            else:
                print("Closing session. History saved.")
                break

        if user_input.lower() in ["disconnect", "exit ssh", "close ssh"]:
            ssh_manager.disconnect()
            continue

        # Step 2: Handle SSH Connection Intent
        is_ssh, ssh_user, ssh_host, ssh_port = ssh_manager.parse_ssh_intent(user_input)
        if is_ssh:
            connected = ssh_manager.connect(host=ssh_host, user=ssh_user, port=ssh_port)
            if connected:
                append_memory_log(f"Connected to remote SSH target: {ssh_manager.active_session['user']}@{ssh_host}:{ssh_port}")
            continue

        # Step 3: Handle Feedback / Corrections (Skip Command Execution)
        if is_user_feedback_or_correction(user_input):
            print("[*] Thinking...")
            feedback_response = f"Understood! I will keep my answers strictly focused on your exact request without adding extra commands or unprompted details. How can I help you next?"
            print(f"\n💡 {feedback_response}\n")
            append_memory_log(f"Acknowledged feedback: '{user_input}'")
            continue

        # Step 4: Prune Memory (Remove > 48h logs)
        active_memory = prune_and_load_memory("linai_memory.md", retention_hours=48)

        # Step 5: Construct Layered Context Prompt
        target_context = f"REMOTE TARGET: {ssh_manager.active_session['user']}@{ssh_manager.active_session['host']} via SSH" if ssh_manager.active_session else "LOCAL HOST MACHINE"

        system_prompt = f"""
=== SYSTEM IDENTITY (linai_so.md) ===
{md_context['so']}

=== OPERATIONAL PLAYBOOK (linai_agent.md) ===
{md_context['agent']}

=== USER PROFILE & TARGET ENVIRONMENT (linai_user.md) ===
Active Execution Target: {target_context}
{md_context['user']}

=== 48-HOUR SESSION MEMORY (linai_memory.md) ===
{active_memory}

=== SKILL MANUAL (linai_skill.md) ===
{md_context['skill']}
"""

        user_prompt = f"""USER REQUEST: {user_input}

INSTRUCTIONS:
- If the query is conversational, a greeting, or asking who you are or how you can help, answer in plain text WITHOUT code blocks.
- If the query is a Linux system task or diagnostic, provide the exact CLI command in a ```bash markdown code block.
- Maintain strict focus on ONLY what was asked (no unprompted side notes or extra commands)."""

        print("[*] Thinking...")
        llm_response = query_ollama(args.model, system_prompt, user_prompt)

        # Step 6: Command Extraction & Execution
        extracted_cmd = extract_command_from_llm(llm_response)

        if extracted_cmd:
            risk_tier, warning_msg = inspect_guardrails(extracted_cmd)

            if risk_tier == "TIER_3_HIGH_RISK":
                print(f"🛡️  [Guardrail Status]: {risk_tier} -> {warning_msg}")
                confirm = input("⚠️  HIGH RISK COMMAND! Type 'CONFIRM' to execute: ").strip()
                should_execute = (confirm == "CONFIRM")
            elif risk_tier == "TIER_2_STATE_CHANGE":
                print(f"🛡️  [Guardrail Status]: {risk_tier} -> {warning_msg}")
                confirm = input("❓ Execute state-changing command? [y/N]: ").strip()
                should_execute = (confirm.lower() == 'y')
            else:
                # Tier 1 Read-Only -> Auto-Execute Diagnostics
                print(f"[*] Running command: {extracted_cmd}...")
                should_execute = True

            if should_execute:
                stdout, stderr, exit_code = execute_shell_command(extracted_cmd, ssh_manager)
                
                if args.show_raw:
                    print(f"\n--- RAW STDOUT ---\n{stdout}\n--- RAW STDERR ---\n{stderr}\n")

                summary = summarize_command_output(args.model, user_input, extracted_cmd, stdout, stderr)
                print(f"\n💡 {summary}\n")
                append_memory_log(f"Executed [{target_context}]: '{extracted_cmd}' -> Result: '{summary[:100]}'")
            else:
                print("[*] Execution canceled by user.\n")
                append_memory_log(f"Canceled execution of '{extracted_cmd}' for query: '{user_input}'")
        else:
            # Conversational / Natural Language Response
            print("\n" + llm_response + "\n")
            append_memory_log(f"Answered query: '{user_input}'")


if __name__ == "__main__":
    main()
