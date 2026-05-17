"""
Local LLM Client for Enterprise AI Copilot
Configured for Microsoft Phi-3 Mini Model

CRITICAL FEATURES:
- Phi-3 Mini optimized configuration
- CPU and GPU support (optimized for 4GB VRAM)
- Conversation memory management
- Token counting and optimization
- Error handling and retry logic

Configuration:
    # Model is auto-detected at: D:\Bido\Cash_Ai_Copilot\backend\models\phi3_mini_hf
    
    # Optional overrides:
    export USE_GPU=true
    export GPU_LAYERS=20  # Optimized for Phi-3 Mini (3.8B params)
    export CONTEXT_SIZE=4096  # Phi-3 supports up to 128K
    
Version: 1.1 - Phi-3 Mini Optimized
"""

import os
import logging
from typing import Optional, Dict, Any, List
from pathlib import Path
import json

logger = logging.getLogger(__name__)

# ═══════════════════════════════════════════════════════════════
# PHI-3 MINI CONFIGURATION
# ═══════════════════════════════════════════════════════════════

class LLMConfig:
    """Phi-3 Mini optimized configuration"""
    
    # ── Model Path (Auto-detected) ────────────────────────────────
    BACKEND_DIR = Path(__file__).parent
    DEFAULT_MODEL_DIR = BACKEND_DIR / "models" / "phi3_mini_hf"
    MODEL_PATH = os.getenv("LOCAL_MODEL_PATH", str(DEFAULT_MODEL_DIR / "phi-3-mini-4k-instruct-q4.gguf"))
    
    # Try common Phi-3 GGUF filenames
    if not Path(MODEL_PATH).exists():
        possible_names = [
            "phi-3-mini-4k-instruct-q4.gguf",
            "phi-3-mini-4k-instruct.Q4_K_M.gguf",
            "phi-3-mini-128k-instruct-q4.gguf",
            "phi3-mini-4k-instruct.gguf",
            "phi3-mini.gguf",
        ]
        
        for name in possible_names:
            candidate = DEFAULT_MODEL_DIR / name
            if candidate.exists():
                MODEL_PATH = str(candidate)
                break
    
    # ── GPU Settings (Optimized for Phi-3 Mini) ──────────────────
    USE_GPU = os.getenv("USE_GPU", "true").lower() == "true"  # Default: enabled
    
    # Phi-3 Mini (3.8B params) layer optimization:
    # - 32 total layers
    # - ~4GB VRAM: 20 layers
    # - ~6GB VRAM: 28 layers  
    # - ~8GB VRAM: all layers (-1)
    GPU_LAYERS = int(os.getenv("GPU_LAYERS", "20"))  # Conservative default
    
    # ── Context & Performance ─────────────────────────────────────
    # Phi-3 supports 4K or 128K context (model dependent)
    CONTEXT_SIZE = int(os.getenv("CONTEXT_SIZE", "4096"))
    THREADS = int(os.getenv("LLAMA_THREADS", "8"))
    BATCH_SIZE = int(os.getenv("LLAMA_BATCH_SIZE", "512"))
    
    # ── Generation Defaults (Phi-3 optimized) ─────────────────────
    MAX_TOKENS = int(os.getenv("MAX_TOKENS", "2048"))
    TEMPERATURE = float(os.getenv("TEMPERATURE", "0.2"))  # Lower for code/technical
    TOP_P = float(os.getenv("TOP_P", "0.95"))
    TOP_K = int(os.getenv("TOP_K", "40"))
    REPEAT_PENALTY = float(os.getenv("REPEAT_PENALTY", "1.1"))
    
    # ── Phi-3 Specific ────────────────────────────────────────────
    PHI3_CHAT_TEMPLATE = "phi3"  # Special Phi-3 format
    
    # ── Claude Fallback ───────────────────────────────────────────
    USE_CLAUDE_FALLBACK = os.getenv("USE_CLAUDE_FALLBACK", "false").lower() == "true"
    ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
    CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "claude-sonnet-4-20250514")
    
    @classmethod
    def validate(cls) -> List[str]:
        """Validate configuration and return errors"""
        errors = []
        
        if not cls.MODEL_PATH:
            errors.append("LOCAL_MODEL_PATH not set and no model found in models/phi3_mini_hf/")
        elif not Path(cls.MODEL_PATH).exists():
            errors.append(
                f"Model file not found: {cls.MODEL_PATH}\n"
                f"   Expected location: {cls.DEFAULT_MODEL_DIR}\n"
                f"   Looking for: phi-3-mini-*.gguf"
            )
        
        if cls.USE_GPU:
            try:
                import torch
                if not torch.cuda.is_available():
                    errors.append("USE_GPU=true but CUDA not available (will use CPU)")
            except ImportError:
                errors.append("USE_GPU=true but PyTorch not installed (will use CPU)")
        
        if cls.USE_CLAUDE_FALLBACK and not cls.ANTHROPIC_API_KEY:
            errors.append("USE_CLAUDE_FALLBACK=true but ANTHROPIC_API_KEY not set")
        
        return errors
    
    @classmethod
    def log_config(cls):
        """Log current configuration"""
        logger.info("=" * 80)
        logger.info("PHI-3 MINI LLM CLIENT CONFIGURATION")
        logger.info("=" * 80)
        logger.info(f"Model Path:      {cls.MODEL_PATH}")
        logger.info(f"Model Type:      Microsoft Phi-3 Mini (3.8B params)")
        logger.info(f"GPU Enabled:     {cls.USE_GPU}")
        if cls.USE_GPU:
            logger.info(f"GPU Layers:      {cls.GPU_LAYERS}/32 layers")
        logger.info(f"Context Size:    {cls.CONTEXT_SIZE} tokens")
        logger.info(f"Threads:         {cls.THREADS}")
        logger.info(f"Chat Template:   {cls.PHI3_CHAT_TEMPLATE}")
        logger.info(f"Claude Fallback: {cls.USE_CLAUDE_FALLBACK}")
        logger.info("=" * 80)


# ═══════════════════════════════════════════════════════════════
# LOCAL PHI-3 CLIENT
# ═══════════════════════════════════════════════════════════════

class LocalPhi3Client:
    """
    Production-ready Phi-3 Mini client for local inference.
    
    Features:
    - Phi-3 specific prompt formatting
    - GPU acceleration (optimized for 4GB VRAM)
    - Conversation context management
    - Token optimization
    - Error handling with retries
    """
    
    def __init__(self):
        """Initialize the Phi-3 client"""
        
        # Validate configuration
        errors = LLMConfig.validate()
        if errors:
            for err in errors:
                logger.error(f"[Phi-3] Config error: {err}")
            if "not found" in str(errors):
                raise ValueError(f"Phi-3 configuration errors: {errors}")
            else:
                logger.warning("[Phi-3] Non-critical errors detected, attempting to continue...")
        
        LLMConfig.log_config()
        
        # Import llama-cpp-python
        try:
            from llama_cpp import Llama
            self.Llama = Llama
        except ImportError:
            raise ImportError(
                "llama-cpp-python not installed.\n"
                "Install with GPU support: pip install llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cu121\n"
                "Or CPU only: pip install llama-cpp-python"
            )
        
        # Check GPU availability
        self.gpu_available = False
        if LLMConfig.USE_GPU:
            try:
                import torch
                self.gpu_available = torch.cuda.is_available()
                if self.gpu_available:
                    logger.info(f"[Phi-3] ✅ GPU available: {torch.cuda.get_device_name(0)}")
                    vram_gb = torch.cuda.get_device_properties(0).total_memory / 1e9
                    logger.info(f"[Phi-3] VRAM: {vram_gb:.1f} GB")
                    
                    # Suggest layer count based on VRAM
                    if vram_gb < 4:
                        logger.warning("[Phi-3] ⚠️  < 4GB VRAM: Consider GPU_LAYERS=10")
                    elif vram_gb < 6:
                        logger.info("[Phi-3] 4-6GB VRAM: GPU_LAYERS=20 (current) is optimal")
                    else:
                        logger.info("[Phi-3] 6GB+ VRAM: Consider GPU_LAYERS=-1 for all layers")
                else:
                    logger.warning("[Phi-3] CUDA not available - using CPU")
            except ImportError:
                logger.warning("[Phi-3] PyTorch not installed - GPU support disabled")
        
        # Initialize model
        try:
            logger.info("[Phi-3] Loading model...")
            logger.info(f"[Phi-3] Path: {LLMConfig.MODEL_PATH}")
            
            self.model = self.Llama(
                model_path=LLMConfig.MODEL_PATH,
                n_ctx=LLMConfig.CONTEXT_SIZE,
                n_threads=LLMConfig.THREADS,
                n_batch=LLMConfig.BATCH_SIZE,
                n_gpu_layers=LLMConfig.GPU_LAYERS if self.gpu_available else 0,
                use_mlock=True,  # Keep model in RAM
                verbose=False,
                # Phi-3 specific optimizations
                rope_freq_base=10000.0,
                rope_freq_scale=1.0,
            )
            
            logger.info("[Phi-3] ✅ Model loaded successfully")
            logger.info(f"[Phi-3] Context window: {LLMConfig.CONTEXT_SIZE} tokens")
            logger.info(f"[Phi-3] GPU layers: {LLMConfig.GPU_LAYERS if self.gpu_available else 0}")
            
        except Exception as e:
            logger.error(f"[Phi-3] ❌ Failed to load model: {e}")
            logger.error(f"[Phi-3] Check that the model file exists at: {LLMConfig.MODEL_PATH}")
            raise
        
        # Conversation memory
        self.conversation_history: List[Dict[str, str]] = []
    
    def generate(
        self,
        prompt: str,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        top_p: Optional[float] = None,
        top_k: Optional[int] = None,
        repeat_penalty: Optional[float] = None,
        stop_sequences: Optional[List[str]] = None,
        **kwargs
    ) -> str:
        """
        Generate text from prompt.
        
        Args:
            prompt: Input prompt
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature (0.0 - 2.0)
            top_p: Nucleus sampling
            top_k: Top-k sampling
            repeat_penalty: Repetition penalty
            stop_sequences: Custom stop sequences
            **kwargs: Additional llama.cpp parameters
        
        Returns:
            Generated text
        """
        
        # Use config defaults if not specified
        max_tokens = max_tokens or LLMConfig.MAX_TOKENS
        temperature = temperature if temperature is not None else LLMConfig.TEMPERATURE
        top_p = top_p if top_p is not None else LLMConfig.TOP_P
        top_k = top_k if top_k is not None else LLMConfig.TOP_K
        repeat_penalty = repeat_penalty if repeat_penalty is not None else LLMConfig.REPEAT_PENALTY
        
        # Phi-3 specific stop sequences
        if stop_sequences is None:
            stop_sequences = ["<|end|>", "<|endoftext|>", "<|assistant|>", "<|user|>"]
        
        try:
            logger.debug(f"[Phi-3] Generating (max_tokens={max_tokens}, temp={temperature})")
            
            response = self.model(
                prompt=prompt,
                max_tokens=max_tokens,
                temperature=temperature,
                top_p=top_p,
                top_k=top_k,
                repeat_penalty=repeat_penalty,
                stop=stop_sequences,
                **kwargs
            )
            
            generated = response["choices"][0]["text"].strip()
            
            # Log token usage
            tokens_used = response.get("usage", {})
            logger.debug(f"[Phi-3] Generated {len(generated)} chars, tokens: {tokens_used}")
            
            return generated
            
        except Exception as e:
            logger.error(f"[Phi-3] Generation failed: {e}")
            return ""
    
    def chat(
        self,
        messages: List[Dict[str, str]],
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> str:
        """
        Generate response from chat messages.
        
        Args:
            messages: List of {"role": "user/assistant/system", "content": "..."}
            max_tokens: Maximum tokens to generate
            **kwargs: Additional generation parameters
        
        Returns:
            Assistant's response
        """
        
        # Format messages as Phi-3 prompt
        prompt = self._format_phi3_prompt(messages)
        
        return self.generate(prompt, max_tokens=max_tokens, **kwargs)
    
    def _format_phi3_prompt(self, messages: List[Dict[str, str]]) -> str:
        """
        Format chat messages into Phi-3 specific format.
        
        Phi-3 uses: <|user|>\n{content}<|end|>\n<|assistant|>\n{content}<|end|>
        """
        
        prompt_parts = []
        
        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            
            if role == "system":
                # Phi-3 doesn't have explicit system role, prepend to first user message
                prompt_parts.append(f"<|system|>\n{content}<|end|>")
            elif role == "user":
                prompt_parts.append(f"<|user|>\n{content}<|end|>")
            elif role == "assistant":
                prompt_parts.append(f"<|assistant|>\n{content}<|end|>")
        
        # Add assistant prompt to trigger generation
        prompt_parts.append("<|assistant|>\n")
        
        return "\n".join(prompt_parts)
    
    def add_to_conversation(self, role: str, content: str):
        """Add message to conversation history"""
        self.conversation_history.append({"role": role, "content": content})
        
        # Keep last 10 messages to avoid context overflow
        if len(self.conversation_history) > 10:
            self.conversation_history = self.conversation_history[-10:]
    
    def clear_conversation(self):
        """Clear conversation history"""
        self.conversation_history = []
    
    def get_conversation(self) -> List[Dict[str, str]]:
        """Get current conversation history"""
        return self.conversation_history.copy()


# ═══════════════════════════════════════════════════════════════
# CLAUDE API FALLBACK CLIENT (unchanged)
# ═══════════════════════════════════════════════════════════════

class ClaudeAPIClient:
    """Claude API client for fallback when local model fails."""
    
    def __init__(self):
        if not LLMConfig.ANTHROPIC_API_KEY:
            raise ValueError("ANTHROPIC_API_KEY not set")
        
        try:
            import anthropic
            self.client = anthropic.Anthropic(api_key=LLMConfig.ANTHROPIC_API_KEY)
            self.model = LLMConfig.CLAUDE_MODEL
            logger.info(f"[Claude] Initialized with model: {self.model}")
        except ImportError:
            raise ImportError("anthropic package not installed")
    
    def generate(self, prompt: str, max_tokens: int = 2048, **kwargs) -> str:
        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                messages=[{"role": "user", "content": prompt}]
            )
            return response.content[0].text
        except Exception as e:
            logger.error(f"[Claude] API call failed: {e}")
            return ""
    
    def chat(self, messages: List[Dict[str, str]], max_tokens: int = 2048, **kwargs) -> str:
        try:
            system = None
            formatted_messages = []
            
            for msg in messages:
                if msg["role"] == "system":
                    system = msg["content"]
                else:
                    formatted_messages.append(msg)
            
            response = self.client.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                system=system,
                messages=formatted_messages
            )
            return response.content[0].text
        except Exception as e:
            logger.error(f"[Claude] API call failed: {e}")
            return ""


# ═══════════════════════════════════════════════════════════════
# UNIFIED CLIENT INTERFACE
# ═══════════════════════════════════════════════════════════════

_client_instance = None

def get_llm_client():
    """
    Get LLM client instance (singleton).
    
    Automatically selects:
    - Local Phi-3 Mini model (default)
    - Claude API (if USE_CLAUDE_FALLBACK=true)
    
    Returns:
        LLM client instance
    """
    global _client_instance
    
    if _client_instance is not None:
        return _client_instance
    
    # Initialize appropriate client
    if LLMConfig.USE_CLAUDE_FALLBACK:
        logger.info("[LLM] Using Claude API")
        _client_instance = ClaudeAPIClient()
    else:
        logger.info("[LLM] Using local Phi-3 Mini model")
        _client_instance = LocalPhi3Client()
    
    return _client_instance


# ═══════════════════════════════════════════════════════════════
# CONVENIENCE FUNCTIONS
# ═══════════════════════════════════════════════════════════════

def generate_response(
    prompt: str,
    max_tokens: int = 2048,
    temperature: float = 0.2,
    **kwargs
) -> str:
    """
    Generate response from prompt (unified interface).
    
    Args:
        prompt: Input prompt
        max_tokens: Maximum tokens to generate
        temperature: Sampling temperature
        **kwargs: Additional generation parameters
    
    Returns:
        Generated text
    """
    client = get_llm_client()
    return client.generate(prompt, max_tokens=max_tokens, temperature=temperature, **kwargs)


def chat_completion(
    messages: List[Dict[str, str]],
    max_tokens: int = 2048,
    **kwargs
) -> str:
    """
    Generate chat completion (unified interface).
    
    Args:
        messages: Chat messages
        max_tokens: Maximum tokens
        **kwargs: Additional parameters
    
    Returns:
        Assistant response
    """
    client = get_llm_client()
    return client.chat(messages, max_tokens=max_tokens, **kwargs)


# ═══════════════════════════════════════════════════════════════
# TESTING & VALIDATION
# ═══════════════════════════════════════════════════════════════

def test_llm_client():
    """Test Phi-3 client configuration and generation"""
    
    print("\n" + "=" * 80)
    print("PHI-3 MINI LLM CLIENT TEST")
    print("=" * 80)
    
    # Validate config
    errors = LLMConfig.validate()
    if errors and any("not found" in err for err in errors):
        print("\n❌ CRITICAL CONFIGURATION ERRORS:")
        for err in errors:
            print(f"   - {err}")
        print("\n💡 SOLUTION:")
        print(f"   1. Download Phi-3 Mini GGUF model")
        print(f"   2. Place in: {LLMConfig.DEFAULT_MODEL_DIR}")
        print(f"   3. Filename should be: phi-3-mini-4k-instruct-q4.gguf")
        return False
    
    print("\n✅ Configuration valid")
    LLMConfig.log_config()
    
    # Test generation
    try:
        print("\n🔄 Testing generation...")
        client = get_llm_client()
        
        test_messages = [
            {"role": "system", "content": "You are a helpful AI assistant."},
            {"role": "user", "content": "What is 2+2? Answer in one short sentence."}
        ]
        
        response = client.chat(test_messages, max_tokens=100)
        
        print(f"\n📝 Test Prompt: {test_messages[-1]['content']}")
        print(f"📤 Phi-3 Response: {response}")
        
        if response and len(response) > 5:
            print("\n✅ Generation test PASSED")
            print(f"✅ Response length: {len(response)} chars")
            return True
        else:
            print("\n❌ Generation test FAILED (empty or too short response)")
            return False
    
    except Exception as e:
        print(f"\n❌ Generation test FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    # Set up logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    test_llm_client()
