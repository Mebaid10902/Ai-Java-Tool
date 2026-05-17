"""
TinyLlama 1.1B — Quick Test Script
Runs 3 prompts and shows output + timing so you can see it working.
"""

import os
import sys
import time
import logging

# ── Setup logging ─────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s — %(message)s"
)
logger = logging.getLogger(__name__)

# ── Load .env if present ──────────────────────────────────────
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# Force dev mode + tinyllama for this test
os.environ["APP_MODE"] = "dev"
os.environ["DEV_MODEL"] = "tinyllama"

MODEL_PATH = "app/models/tinyllama-1.1b-chat-q4.gguf"

# ── Pre-flight check ──────────────────────────────────────────
print()
print("=" * 60)
print("  TinyLlama 1.1B — Test")
print("=" * 60)

if not os.path.exists(MODEL_PATH):
    print(f"\n[ERROR] Model not found: {MODEL_PATH}")
    print("  Run setup_tinyllama.bat first to download it.")
    sys.exit(1)

size_mb = os.path.getsize(MODEL_PATH) / 1024 / 1024
print(f"\n  Model : {MODEL_PATH}")
print(f"  Size  : {size_mb:.0f} MB")
print(f"  Mode  : DEV (CPU)")
print()

# ── Load model ────────────────────────────────────────────────
print("Loading model (may take 5-15 seconds on first load)...")
t_load = time.time()

try:
    from llama_cpp import Llama

    model = Llama(
        model_path=MODEL_PATH,
        n_ctx=2048,
        n_threads=int(os.getenv("LLAMA_THREADS", "4")),
        n_gpu_layers=0,       # CPU only
        use_mlock=False,      # Windows-safe
        verbose=False,
    )
    load_time = time.time() - t_load
    print(f"  ✓ Loaded in {load_time:.1f}s\n")

except ImportError:
    print("[ERROR] llama-cpp-python not installed.")
    print("  Run: pip install llama-cpp-python --prefer-binary")
    sys.exit(1)
except Exception as e:
    print(f"[ERROR] Failed to load model: {e}")
    sys.exit(1)


# ── Helper ────────────────────────────────────────────────────
def ask(label: str, system: str, user: str, max_tokens: int = 150) -> None:
    """Run one prompt and print result with timing."""
    prompt = (
        f"<|system|>\n{system}\n</s>\n"
        f"<|user|>\n{user}\n</s>\n"
        f"<|assistant|>\n"
    )

    print(f"{'─' * 60}")
    print(f"  TEST: {label}")
    print(f"  Q: {user}")

    t0 = time.time()
    try:
        response = model(
            prompt=prompt,
            max_tokens=max_tokens,
            temperature=0.2,
            top_p=0.95,
            stop=["</s>", "\n\n\n", "<|user|>"],
            echo=False,
        )
        elapsed = time.time() - t0
        text = response["choices"][0]["text"].strip()
        tokens = response["usage"]["completion_tokens"]
        tps = tokens / elapsed if elapsed > 0 else 0

        print(f"  A: {text}")
        print(f"     [{tokens} tokens, {elapsed:.1f}s, {tps:.1f} tok/s]")
    except Exception as e:
        print(f"  [ERROR] {e}")
    print()


# ── Run 3 tests ───────────────────────────────────────────────
print("=" * 60)
print("  Running 3 tests...")
print("=" * 60)
print()

ask(
    label="Basic greeting",
    system="You are a helpful assistant. Be concise.",
    user="Say hello and tell me what you can help with in 2 sentences.",
    max_tokens=80,
)

ask(
    label="Simple reasoning",
    system="You are a helpful assistant. Be concise.",
    user="What is 17 multiplied by 8? Show your working briefly.",
    max_tokens=60,
)

ask(
    label="Code generation",
    system="You are a Python expert. Write clean, minimal code.",
    user="Write a Python function that returns the fibonacci sequence up to n.",
    max_tokens=150,
)

# ── Summary ───────────────────────────────────────────────────
print("=" * 60)
print("  All tests complete!")
print()
print("  Next steps:")
print("  - Import in your code: from llm_client_v2 import generate_with_system")
print("  - Or use the client:   from llm_client_v2 import get_llm_client")
print("  - Switch to Claude API anytime: set USE_CLAUDE_API=true in .env")
print("=" * 60)
print()

# Cleanup
del model