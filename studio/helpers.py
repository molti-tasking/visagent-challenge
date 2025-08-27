import os
import time
from typing import Any

from langchain_community.llms.fake import FakeListLLM
from langchain_openai import ChatOpenAI, AzureChatOpenAI

from dotenv import load_dotenv
load_dotenv()

# Import metrics tracking if available
try:
    from metrics.collector import MetricsCollector
    METRICS_ENABLED = True
except ImportError:
    METRICS_ENABLED = False


class MetricsTrackingLLMWrapper:
    """Wrapper to track LLM calls with metrics collection."""
    
    def __init__(self, llm, node_name: str = "unknown"):
        self.llm = llm
        self.node_name = node_name
        self.collector = MetricsCollector() if METRICS_ENABLED else None
    
    def __getattr__(self, name):
        """Pass through all attributes to the wrapped LLM."""
        return getattr(self.llm, name)
    
    def invoke(self, *args, **kwargs):
        """Wrap invoke method to track metrics."""
        if not METRICS_ENABLED or not self.collector:
            return self.llm.invoke(*args, **kwargs)
        
        start_time = time.time()
        provider = os.getenv("LLM_PROVIDER", "openai")
        
        # For OpenAI provider, try to use callback for accurate token tracking
        if provider.lower() == "openai":
            try:
                from langchain_community.callbacks import get_openai_callback
                
                with get_openai_callback() as cb:
                    result = self.llm.invoke(*args, **kwargs)
                    duration = time.time() - start_time
                    
                    # Track the LLM call with actual token counts
                    self.collector.track_llm_call(
                        node_name=self.node_name,
                        model=getattr(cb, 'model_name', getattr(self.llm, 'model_name', 'gpt-4o')),
                        tokens={
                            'prompt': cb.prompt_tokens,
                            'completion': cb.completion_tokens
                        },
                        duration=duration,
                        temperature=getattr(self.llm, 'temperature', 0.0),
                        max_tokens=getattr(self.llm, 'max_tokens', 4096)
                    )
                    return result
                    
            except ImportError:
                pass
        
        # Fallback: track timing only
        result = self.llm.invoke(*args, **kwargs)
        duration = time.time() - start_time
        
        model_name = (
            getattr(self.llm, 'deployment_name', None) or 
            getattr(self.llm, 'model_name', None) or 
            'unknown'
        )
        
        self.collector.track_llm_call(
            node_name=self.node_name,
            model=model_name,
            tokens={'prompt': 0, 'completion': 0},
            duration=duration,
            temperature=getattr(self.llm, 'temperature', 0.0),
            max_tokens=getattr(self.llm, 'max_tokens', 4096)
        )
        
        return result
    
    def with_structured_output(self, *args, **kwargs):
        """Wrap with_structured_output to maintain tracking."""
        structured_llm = self.llm.with_structured_output(*args, **kwargs)
        return MetricsTrackingLLMWrapper(structured_llm, self.node_name)


def get_llm(node_name: str = "unknown", **kw: Any) -> AzureChatOpenAI | FakeListLLM | ChatOpenAI:
    """
    Return a Chat-compatible LLM whose backend (OpenAI, Azure, local stub…)
    is selected by env-vars.  Extra **kw flow through so nodes can override
    temperature, max_tokens, etc. without knowing the backend.

    Mini challenge evaluation server uses azure openai to run your submission.
    You don't need to fill in the azure openai endpoint and api key, 
    but you need to fill in the openai api key and model name to run locally.
    
    Args:
        node_name: Name of the node calling this function (for metrics tracking)
        **kw: Additional keyword arguments passed to the LLM
    """
    provider = os.getenv("LLM_PROVIDER", "openai")

    if provider.lower() == "azure":
        llm = AzureChatOpenAI(
            azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"],
            api_key       =os.environ["AZURE_OPENAI_API_KEY"],
            deployment_name=os.getenv("AZURE_OPENAI_DEPLOYMENT", "gpt-4o"), # For submission, the default value is always gpt-4o, but you can choose from o1, o3 and o4-mini too.
            api_version   =os.getenv("AZURE_OPENAI_API_VERSION", "2025-01-01-preview"),
            **kw,
        )
    elif provider.lower() == "local-echo":
        llm = FakeListLLM(responses=["This is a stub."])
    else:
        llm = ChatOpenAI(
            api_key =os.getenv("OPENAI_API_KEY"),
            model_name=os.getenv("OPENAI_MODEL", "gpt-4o"),
            **kw,
        )
    
    # Wrap with metrics tracking if enabled
    if METRICS_ENABLED and node_name != "unknown":
        return MetricsTrackingLLMWrapper(llm, node_name)
    
    return llm


class ConciseMetricsTrackingWrapper(MetricsTrackingLLMWrapper):
    """Extended wrapper with text length validation and tracking."""
    
    def __init__(self, llm, node_name: str = "unknown", text_constraints: dict = None):
        super().__init__(llm, node_name)
        self.text_constraints = text_constraints or {}
    
    def invoke(self, *args, **kwargs):
        """Wrap invoke method to track text length metrics."""
        result = super().invoke(*args, **kwargs)
        
        # Track text length metrics if response contains text content
        if hasattr(result, 'content') and self.collector and result.content:
            text_content = result.content
            word_count = len(text_content.split())
            char_count = len(text_content)
            
            # Track text metrics in global metrics
            self.collector.track_global(f'{self.node_name}_word_count', word_count)
            self.collector.track_global(f'{self.node_name}_char_count', char_count)
            
            # Check length constraints if specified
            max_words = self.text_constraints.get('max_words')
            if max_words:
                meets_constraint = word_count <= max_words
                self.collector.track_global(f'{self.node_name}_meets_word_constraint', meets_constraint)
                if not meets_constraint:
                    print(f"WARNING: {self.node_name} generated {word_count} words (max {max_words})")
        
        return result
    
    def with_structured_output(self, *args, **kwargs):
        """Wrap with_structured_output to maintain tracking."""
        structured_llm = self.llm.with_structured_output(*args, **kwargs)
        return ConciseMetricsTrackingWrapper(structured_llm, self.node_name, self.text_constraints)


def get_concise_llm(node_name: str = "concise", text_type: str = "narrative", max_words: int = None, **kw) -> Any:
    """
    Return LLM configured for concise output with text length tracking.
    
    Args:
        node_name: Name of the node for metrics tracking
        text_type: Type of text being generated (narrative, ideas, code, evaluation)
        max_words: Maximum word count constraint for validation
        **kw: Additional keyword arguments passed to the LLM
    
    Returns:
        LLM wrapper configured for concise generation with metrics tracking
    """
    # Parameter presets optimized for conciseness
    presets = {
        'narrative': {'temperature': 0.3, 'max_tokens': 300},
        'ideas': {'temperature': 0.2, 'max_tokens': 200},
        'code': {'temperature': 0.1, 'max_tokens': 800},
        'evaluation': {'temperature': 0.1, 'max_tokens': 400}
    }
    
    # Apply preset parameters
    params = {**presets.get(text_type, presets['narrative']), **kw}
    
    # Set up text constraints
    text_constraints = {}
    if max_words:
        text_constraints['max_words'] = max_words
    
    # Get base LLM with concise parameters
    provider = os.getenv("LLM_PROVIDER", "openai")
    full_node_name = f"{node_name}_{text_type}" if text_type != "narrative" else node_name

    if provider.lower() == "azure":
        llm = AzureChatOpenAI(
            azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"],
            api_key=os.environ["AZURE_OPENAI_API_KEY"],
            deployment_name=os.getenv("AZURE_OPENAI_DEPLOYMENT", "gpt-4o"),
            api_version=os.getenv("AZURE_OPENAI_API_VERSION", "2025-01-01-preview"),
            **params,
        )
    elif provider.lower() == "local-echo":
        llm = FakeListLLM(responses=["This is a concise stub response."])
    else:
        llm = ChatOpenAI(
            api_key=os.getenv("OPENAI_API_KEY"),
            model_name=os.getenv("OPENAI_MODEL", "gpt-4o"),
            **params,
        )
    
    # Wrap with enhanced metrics tracking if enabled
    if METRICS_ENABLED and full_node_name != "unknown":
        return ConciseMetricsTrackingWrapper(llm, full_node_name, text_constraints)
    
    return llm


def validate_text_length(text: str, max_words: int = 50, node_name: str = "unknown") -> tuple[bool, str]:
    """
    Validate text length against constraints.
    
    Args:
        text: Text to validate
        max_words: Maximum allowed word count
        node_name: Node name for metrics tracking
        
    Returns:
        Tuple of (is_valid, message)
    """
    word_count = len(text.split())
    
    # Track validation metrics
    if METRICS_ENABLED:
        collector = MetricsCollector()
        collector.track_global(f'{node_name}_validation_word_count', word_count)
        collector.track_global(f'{node_name}_meets_validation_constraint', word_count <= max_words)
    
    if word_count > max_words:
        return False, f"Text too long: {word_count} words (max {max_words})"
    return True, "Length acceptable"


def score_conciseness(text: str, node_name: str = "unknown") -> float:
    """
    Score text conciseness from 0-10 based on word density and length.
    
    Args:
        text: Text to score
        node_name: Node name for metrics tracking
        
    Returns:
        Conciseness score (0-10, higher is more concise)
    """
    if not text.strip():
        return 0.0
    
    word_count = len(text.split())
    char_count = len(text)
    
    # Scoring algorithm based on research findings
    # Prefer shorter words (higher char/word ratio is good for technical text)
    avg_word_length = char_count / word_count if word_count > 0 else 0
    density_score = min(10, max(0, 10 - (avg_word_length - 4)))  # Optimal around 4 chars/word
    
    # Penalize excessive length (diminishing returns after 50 words)
    length_penalty = max(0, (word_count - 50) / 10) if word_count > 50 else 0
    length_score = max(0, 10 - length_penalty)
    
    # Combined score
    conciseness_score = round((density_score + length_score) / 2, 1)
    
    # Track metrics
    if METRICS_ENABLED:
        collector = MetricsCollector()
        collector.track_global(f'{node_name}_conciseness_score', conciseness_score)
        collector.track_global(f'{node_name}_avg_word_length', avg_word_length)
    
    return conciseness_score
