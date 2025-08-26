import os
import time
from functools import wraps
from typing import Any, Callable

from .collector import MetricsCollector


def track_llm_usage(node_name: str, temperature: float = 0.0, max_tokens: int = 4096):
    """Decorator for automatic LLM call tracking.
    
    Args:
        node_name: Name of the node/function for tracking
        temperature: LLM temperature setting
        max_tokens: Maximum tokens setting
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            start_time = time.time()
            collector = MetricsCollector()
            
            # Check LLM provider for callback compatibility
            provider = os.getenv("LLM_PROVIDER", "openai")
            
            # For OpenAI provider, try to use callback for accurate token tracking
            if provider.lower() == "openai":
                try:
                    from langchain_community.callbacks import get_openai_callback
                    
                    with get_openai_callback() as cb:
                        result = func(*args, **kwargs)
                        duration = time.time() - start_time
                        
                        # Track the LLM call with actual token counts
                        collector.track_llm_call(
                            node_name=node_name,
                            model=getattr(cb, 'model_name', 'gpt-4o'),
                            tokens={
                                'prompt': cb.prompt_tokens,
                                'completion': cb.completion_tokens
                            },
                            duration=duration,
                            temperature=temperature,
                            max_tokens=max_tokens
                        )
                        
                except ImportError:
                    # Fallback if langchain_community not available
                    result = func(*args, **kwargs)
                    duration = time.time() - start_time
                    
                    collector.track_llm_call(
                        node_name=node_name,
                        model="gpt-4o",
                        tokens={'prompt': 0, 'completion': 0},
                        duration=duration,
                        temperature=temperature,
                        max_tokens=max_tokens
                    )
            else:
                # For Azure or other providers, track timing only
                result = func(*args, **kwargs)
                duration = time.time() - start_time
                
                # Estimate tokens based on duration (rough approximation)
                estimated_tokens = int(duration * 100)  # ~100 tokens/second
                
                collector.track_llm_call(
                    node_name=node_name,
                    model=os.getenv("AZURE_OPENAI_DEPLOYMENT", "gpt-4o"),
                    tokens={'prompt': estimated_tokens // 2, 'completion': estimated_tokens // 2},
                    duration=duration,
                    temperature=temperature,
                    max_tokens=max_tokens
                )
            
            return result
        
        return wrapper
    return decorator


def track_function_duration(metric_name: str):
    """Generic decorator to track function execution duration.
    
    Args:
        metric_name: Name of the metric to track
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            start_time = time.time()
            result = func(*args, **kwargs)
            duration = time.time() - start_time
            
            collector = MetricsCollector()
            collector.track_global(f"{metric_name}_duration_seconds", duration)
            
            return result
        
        return wrapper
    return decorator