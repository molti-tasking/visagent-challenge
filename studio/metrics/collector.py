import threading
import time
import json
import uuid
from typing import Dict, List, Optional, Any
from datetime import datetime


class MetricsCollector:
    """Thread-safe singleton for collecting and aggregating performance metrics."""
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        
        with self._lock:
            if not self._initialized:
                self.metrics = {
                    'llm': [],
                    'visualization': [],
                    'global': {},
                    'start_time': time.time()
                }
                self._initialized = True
    
    def track_llm_call(
        self,
        node_name: str,
        model: str,
        tokens: Dict[str, int],
        duration: float,
        temperature: float = 0.0,
        max_tokens: int = 4096
    ) -> None:
        """Track an LLM API call with token usage and timing."""
        prompt_tokens = tokens.get('prompt', 0) or tokens.get('prompt_tokens', 0)
        completion_tokens = tokens.get('completion', 0) or tokens.get('completion_tokens', 0)
        total_tokens = prompt_tokens + completion_tokens
        
        metric = {
            'node_name': node_name,
            'model': model,
            'temperature': temperature,
            'max_tokens': max_tokens,
            'prompt_tokens': prompt_tokens,
            'completion_tokens': completion_tokens,
            'total_tokens': total_tokens,
            'duration_seconds': duration,
            'timestamp': datetime.now().isoformat()
        }
        
        with self._lock:
            self.metrics['llm'].append(metric)
    
    def track_visualization(
        self,
        viz_id: str,
        title: str,
        used_columns: List[str],
        data_points_count: int,
        visualization_type: str,
        generation_duration: float,
        success: bool,
        error_type: Optional[str] = None
    ) -> None:
        """Track a visualization generation attempt."""
        metric = {
            'visualization_id': viz_id or str(uuid.uuid4()),
            'title': title,
            'used_columns': used_columns,
            'data_points_count': data_points_count,
            'visualization_type': visualization_type,
            'generation_duration_seconds': generation_duration,
            'success': success,
            'error_type': error_type,
            'timestamp': datetime.now().isoformat()
        }
        
        with self._lock:
            self.metrics['visualization'].append(metric)
    
    def track_global(self, key: str, value: Any) -> None:
        """Track a global metric."""
        with self._lock:
            self.metrics['global'][key] = value
    
    def calculate_global_metrics(self) -> Dict:
        """Calculate aggregated global metrics."""
        with self._lock:
            llm_metrics = self.metrics['llm']         

            total_tokens = sum(m['total_tokens'] for m in llm_metrics)
            
            runtime_from_tracking = self.metrics['global'].get('total_runtime_seconds')
            if runtime_from_tracking is not None:
                # Use the runtime set by the tracking system if available
                runtime = runtime_from_tracking
            else:
                # Fall back to calculating from start time
                runtime = time.time() - self.metrics['start_time']
            
            # Start with all tracked global metrics
            result = self.metrics['global'].copy()
            
            # Override with calculated metrics that should always be computed
            result.update({
                'dataset_rows': self.metrics['global'].get('dataset_rows', 0),
                'dataset_columns': self.metrics['global'].get('dataset_columns', 0),
                'dataset_size_bytes': self.metrics['global'].get('dataset_size_bytes', 0),
                'total_runtime_seconds': runtime,
                'total_stories_generated': self.metrics['global'].get('total_stories_generated', 0),
                'total_llm_completions': len(llm_metrics),
                'total_tokens_consumed': total_tokens,
                'timestamp': datetime.now().isoformat()
            })
            
            return result
    
    def get_report(self) -> Dict:
        """Get a complete performance report."""
        return {
            'global_metrics': self.calculate_global_metrics(),
            'llm_metrics': self.metrics['llm'].copy(),
            'visualization_metrics': self.metrics['visualization'].copy(),
            'generation_timestamp': datetime.now().isoformat(),
            'agent_version': '1.0'
        }
    
    def save_to_json(self, filepath: str = 'metrics_output.json') -> None:
        """Save metrics to a JSON file."""
        report = self.get_report()
        with open(filepath, 'w') as f:
            json.dump(report, f, indent=2, default=str)
    
    def reset(self) -> None:
        """Reset all collected metrics."""
        with self._lock:
            self.metrics = {
                'llm': [],
                'visualization': [],
                'global': {},
                'start_time': time.time()
            }
