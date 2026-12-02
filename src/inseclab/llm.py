"""LLM provider switch. INSECLAB_PROVIDER=anthropic|ollama, INSECLAB_MODEL=<name>."""
import os

DEFAULT_MODELS = {"anthropic": "claude-haiku-5-5", "ollama": "qwen2.5-coder:7b"}


def get_llm(temperature: float = 0.0):
    provider = os.getenv(
        "INSECLAB_PROVIDER", "anthropic" if os.getenv("ANTHROPIC_API_KEY") else "ollama"
    )
    model = os.getenv("INSECLAB_MODEL", DEFAULT_MODELS[provider])
    if provider == "anthropic":
        from langchain_anthropic import ChatAnthropic

        return ChatAnthropic(model=model, temperature=temperature)
    if provider == "ollama":
        from langchain_ollama import ChatOllama

        return ChatOllama(model=model, temperature=temperature)
    raise ValueError(f"Unknown INSECLAB_PROVIDER: {provider}")
