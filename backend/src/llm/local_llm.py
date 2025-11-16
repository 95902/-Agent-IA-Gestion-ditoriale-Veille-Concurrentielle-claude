"""
Local LLM Manager - Interface for local language models

Provides unified interface for local LLM inference:
- LLaMA models via llama-cpp-python
- Mistral models
- Model loading and caching
- Temperature and parameter control
"""

from typing import Optional, Dict, List
import logging
from pathlib import Path

try:
    from langchain.llms import LlamaCpp
    from langchain.callbacks.manager import CallbackManager
    from langchain.callbacks.streaming_stdout import StreamingStdOutCallbackHandler
except ImportError:
    logging.warning("LangChain not installed")

logger = logging.getLogger(__name__)


class LocalLLM:
    """
    Local LLM manager for text generation

    Supports:
    - LLaMA 2/3 models (GGUF format)
    - Mistral models (GGUF format)
    - Temperature control
    - Max tokens control
    - Context window management

    Example:
        >>> llm = LocalLLM(model_path="./models/mistral-7b.gguf")
        >>> response = llm.generate("Write an article about AI")
    """

    def __init__(
        self,
        model_path: str,
        model_type: str = "mistral",
        temperature: float = 0.7,
        max_tokens: int = 2000,
        context_window: int = 4096,
        device: str = "cpu",
        n_threads: Optional[int] = None,
        verbose: bool = False
    ):
        """
        Initialize Local LLM

        Args:
            model_path: Path to GGUF model file
            model_type: Model type (mistral, llama, etc.)
            temperature: Sampling temperature (0-1)
            max_tokens: Maximum tokens to generate
            context_window: Context window size
            device: Device to use (cpu or cuda)
            n_threads: Number of CPU threads (None = auto)
            verbose: Enable verbose output
        """
        self.model_path = Path(model_path)
        self.model_type = model_type
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.context_window = context_window
        self.device = device
        self.verbose = verbose

        # Check model exists
        if not self.model_path.exists():
            raise FileNotFoundError(
                f"Model not found: {self.model_path}\n"
                f"Download models using scripts/download_models.sh"
            )

        # Initialize model (lazy loading)
        self._llm = None
        self._n_threads = n_threads

        logger.info(f"LocalLLM initialized with {model_type} model: {model_path}")

    @property
    def llm(self):
        """Lazy load the model"""
        if self._llm is None:
            self._load_model()
        return self._llm

    def _load_model(self):
        """Load the LLM model"""
        logger.info(f"Loading LLM model from {self.model_path}")

        # Setup callbacks
        if self.verbose:
            callback_manager = CallbackManager([StreamingStdOutCallbackHandler()])
        else:
            callback_manager = None

        # Determine GPU layers (0 for CPU-only)
        n_gpu_layers = 0
        if self.device == "cuda":
            n_gpu_layers = -1  # Use all layers on GPU

        # Load model using llama-cpp-python via LangChain
        self._llm = LlamaCpp(
            model_path=str(self.model_path),
            temperature=self.temperature,
            max_tokens=self.max_tokens,
            top_p=0.95,
            n_ctx=self.context_window,
            n_gpu_layers=n_gpu_layers,
            n_threads=self._n_threads,
            callback_manager=callback_manager,
            verbose=self.verbose,
            streaming=False
        )

        logger.info("Model loaded successfully")

    def generate(
        self,
        prompt: str,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        stop: Optional[List[str]] = None
    ) -> str:
        """
        Generate text from prompt

        Args:
            prompt: Input prompt
            temperature: Override default temperature
            max_tokens: Override default max tokens
            stop: Stop sequences

        Returns:
            Generated text
        """
        # Use provided params or defaults
        temp = temperature if temperature is not None else self.temperature
        tokens = max_tokens if max_tokens is not None else self.max_tokens

        # Temporarily override parameters
        original_temp = self.llm.temperature
        original_max = self.llm.max_tokens

        self.llm.temperature = temp
        self.llm.max_tokens = tokens

        try:
            logger.debug(f"Generating with prompt length: {len(prompt)}")

            # Generate
            result = self.llm(prompt, stop=stop)

            logger.debug(f"Generated {len(result)} characters")

            return result

        finally:
            # Restore original parameters
            self.llm.temperature = original_temp
            self.llm.max_tokens = original_max

    def generate_with_system_prompt(
        self,
        system_prompt: str,
        user_prompt: str,
        **kwargs
    ) -> str:
        """
        Generate with system and user prompts

        Formats prompts according to model type

        Args:
            system_prompt: System instruction
            user_prompt: User query
            **kwargs: Additional generation params

        Returns:
            Generated text
        """
        # Format prompt based on model type
        if self.model_type == "mistral":
            # Mistral Instruct format
            full_prompt = f"<s>[INST] {system_prompt}\n\n{user_prompt} [/INST]"
        elif self.model_type == "llama":
            # LLaMA 2/3 chat format
            full_prompt = (
                f"<s>[INST] <<SYS>>\n{system_prompt}\n<</SYS>>\n\n"
                f"{user_prompt} [/INST]"
            )
        else:
            # Generic format
            full_prompt = f"{system_prompt}\n\n{user_prompt}"

        return self.generate(full_prompt, **kwargs)

    def count_tokens(self, text: str) -> int:
        """
        Estimate token count for text

        Note: This is an approximation
        """
        # Simple estimation: ~4 chars per token
        return len(text) // 4

    def check_context_length(self, text: str) -> bool:
        """Check if text fits in context window"""
        token_count = self.count_tokens(text)
        return token_count <= self.context_window

    def truncate_to_context(self, text: str) -> str:
        """Truncate text to fit context window"""
        max_chars = self.context_window * 4  # Approximate
        if len(text) <= max_chars:
            return text
        return text[:max_chars]

    def get_model_info(self) -> Dict:
        """Get model information"""
        return {
            "model_path": str(self.model_path),
            "model_type": self.model_type,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "context_window": self.context_window,
            "device": self.device,
            "model_loaded": self._llm is not None
        }


# Example usage
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    # Example model path (adjust to your setup)
    model_path = "./models/llm/mistral-7b-instruct.gguf"

    # Check if model exists
    if not Path(model_path).exists():
        print(f"⚠️  Model not found: {model_path}")
        print("Please download a model first using scripts/download_models.sh")
        exit(1)

    # Create LLM
    llm = LocalLLM(
        model_path=model_path,
        model_type="mistral",
        temperature=0.7,
        max_tokens=500,
        verbose=True
    )

    # Test generation
    print("\n=== TESTING LOCAL LLM ===\n")

    prompt = "Écris un court paragraphe sur l'intelligence artificielle."

    print(f"Prompt: {prompt}\n")
    print("Generating...\n")

    response = llm.generate(prompt, max_tokens=200)

    print(f"Response:\n{response}\n")

    # Test with system prompt
    print("\n=== WITH SYSTEM PROMPT ===\n")

    system_prompt = "Tu es un expert en rédaction d'articles de blog professionnels."
    user_prompt = "Écris une introduction pour un article sur les avantages de l'IA pour les entreprises."

    response = llm.generate_with_system_prompt(
        system_prompt,
        user_prompt,
        max_tokens=300
    )

    print(f"Response:\n{response}\n")

    # Model info
    print("\n=== MODEL INFO ===")
    info = llm.get_model_info()
    for key, value in info.items():
        print(f"{key}: {value}")
