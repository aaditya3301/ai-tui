# AI Terminal

A minimal terminal UI for chatting with local LLMs via Ollama.

![Python](https://img.shields.io/badge/Python-3.10+-blue)
![License](https://img.shields.io/badge/License-MIT-green)

## Setup

```bash
# Clone
git clone https://github.com/aaditya3301/ai-tui.git
cd ai-tui

# Install
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Run
python app.py
```

> Requires [Ollama](https://ollama.com) running locally.

## Keys

| Key | Action |
|-----|--------|
| `Enter` | Send |
| `Ctrl+O` | Model |
| `Ctrl+L` | Clear |
| `Ctrl+C` | Quit |

## License

MIT
