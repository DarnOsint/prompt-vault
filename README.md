# Prompt Vault

A version-controlled prompt management system for teams and AI agents.

## 💖 Support This Project — Donations Keep It Free!

If you find Prompt Vault useful, please consider donating to support continued development.

**Bitcoin (BTC):**
```
bc1pzwa89e05x3ym25729tdduc0t77ktpe2xf24mwlw6ryamx3dz6v9q478eul
```

**Solana (SOL):**
```
DScse4Skd1JpW3sc7RrdMeJdZVkUpXw6X98B28Uv9Gmp
```

---

## Features

- **Prompt versioning** — track every change to your prompts with full history and diffs.
- **Template rendering** — use Jinja2 variables inside prompts for dynamic content.
- **A/B testing** — run experiments on prompt variants with statistical significance testing.
- **Usage metrics** — track usage counts, quality scores, and generate performance reports.
- **SQLite persistence** — all data stored locally in a single file, no external database needed.
- **Search and tagging** — find prompts by name, content, or tags.

## Quick Start

```python
from prompt_vault import PromptVault

vault = PromptVault("my_prompts.db")

# Save a prompt
vault.save(
    name="greeting",
    content="Hello, {{ name }}! Welcome to {{ service }}.",
    tags=["onboarding", "greeting"],
    metadata={"author": "team-a"},
    template_vars=["name", "service"],
)

# Load and render
prompt = vault.load("greeting")
rendered = prompt.render(name="Alice", service="Acme Corp")
print(rendered)  # "Hello, Alice! Welcome to Acme Corp."

# Search
results = vault.search("greeting")

# Version history
versions = vault.get_version("greeting")
```

## Installation

```bash
pip install -r requirements.txt
```

See [INSTALL.md](INSTALL.md) for detailed instructions.

## Examples

- [Basic vault operations](examples/basic_vault.py)
- [A/B testing prompts](examples/ab_testing.py)

## License

[MIT](LICENSE) — 2025 DarnOsint
