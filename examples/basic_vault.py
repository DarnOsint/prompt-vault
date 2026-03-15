"""Basic Prompt Vault usage examples."""

from prompt_vault import PromptVault

def main() -> None:
    vault = PromptVault("demo.db")

    # --- Save prompts -----------------------------------------------------
    vault.save(
        name="greeting",
        content="Hello, {{ name }}! Welcome to {{ service }}.",
        tags=["onboarding"],
        template_vars=["name", "service"],
    )

    vault.save(
        name="summary",
        content="Summarize the following text in {{ style }} style:\n\n{{ text }}",
        tags=["summarization", "llm"],
        template_vars=["style", "text"],
    )

    # --- Load and render --------------------------------------------------
    prompt = vault.load("greeting")
    print("Rendered:", prompt.render(name="Alice", service="Acme Corp"))

    # --- Update a prompt (auto-increments version) ------------------------
    vault.save(
        name="greeting",
        content="Hi {{ name }}, glad to have you at {{ service }}!",
        tags=["onboarding", "v2"],
        template_vars=["name", "service"],
    )

    # --- Version history --------------------------------------------------
    versions = vault.get_version("greeting")
    print(f"\n'greeting' has {len(versions)} versions:")
    for v in versions:
        print(f"  v{v.version}: {v.content[:50]}...")

    # --- Diff between versions --------------------------------------------
    diff = vault.versions.diff("greeting", 1, 2)
    print("\nDiff v1 -> v2:")
    print(diff)

    # --- Search -----------------------------------------------------------
    results = vault.search("onboarding")
    print(f"\nSearch 'onboarding': {len(results)} result(s)")

    # --- List all prompts -------------------------------------------------
    all_prompts = vault.list()
    print(f"Total prompts in vault: {len(all_prompts)}")

    # --- Delete -----------------------------------------------------------
    vault.delete("summary")
    print("Deleted 'summary'")

    vault.close()
    print("\nDone.")


if __name__ == "__main__":
    main()
