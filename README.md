# 🚀 LinAI: Autonomous Linux Systems & SRE AI Assistant Agent

LinAI is a local, privacy-focused AI Agent that converts natural language intent into verified Linux CLI commands and automated system diagnostics.

## 🌟 Key Features
- **5-File Layered Context Architecture:** Modular context using Open Claude design (`so`, `agent`, `user`, `memory`, `skill`).
- **Local & Air-Gapped:** Powered 100% locally by **Ollama** (`qwen2.5:3b`, `llama3.2`, `mistral`).
- **3-Tiered Safety Guardrails:** Auto-executes read-only diagnostics while trapping high-risk operations behind authorization gates.
- **Interactive SSH Mode:** Connect to remote Linux hosts via `ssh user@IP`.
- **48-Hour Rolling Memory:** Automatically prunes state log entries older than 48 hours.

How to Run LinAI.py
Launching Local Interactive Mode (Default)
To start LinAI with the default model (qwen2.5:3b), 
run:
python3 LinAI.py
