"""Performance metrics tracking for VisAgent challenge."""

from .collector import MetricsCollector

# Create global singleton instance
metrics_collector = MetricsCollector()

__all__ = ['MetricsCollector', 'metrics_collector']
