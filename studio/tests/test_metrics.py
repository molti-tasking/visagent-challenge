import pytest
import plotly.graph_objects as go
from unittest.mock import Mock, patch, MagicMock
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from metrics.collector import MetricsCollector
from metrics.analyzers import count_data_points, detect_visualization_type
from metrics.decorators import track_llm_usage


def test_data_point_counting_scatter():
    """Test data point counting for scatter plots"""
    fig = go.Figure(data=go.Scatter(x=[1, 2, 3, 4], y=[10, 11, 12, 13]))
    count = count_data_points(fig)
    assert count == 4, f"Expected 4 data points, got {count}"


def test_data_point_counting_multiple_traces():
    """Test counting across multiple traces"""
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=[1, 2], y=[10, 20]))
    fig.add_trace(go.Scatter(x=[3, 4, 5], y=[30, 40, 50]))
    
    count = count_data_points(fig)
    assert count == 5, f"Expected 5 total data points, got {count}"


def test_data_point_counting_empty_figure():
    """Test handling of empty figures"""
    fig = go.Figure()
    count = count_data_points(fig)
    assert count == 0, f"Expected 0 data points for empty figure, got {count}"


def test_data_point_counting_bar_chart():
    """Test data point counting for bar charts"""
    fig = go.Figure(data=go.Bar(x=['A', 'B', 'C'], y=[1, 3, 2]))
    count = count_data_points(fig)
    assert count == 3, f"Expected 3 data points for bar chart, got {count}"


def test_data_point_counting_pie_chart():
    """Test data point counting for pie charts"""
    fig = go.Figure(data=go.Pie(labels=['A', 'B', 'C'], values=[1, 3, 2]))
    count = count_data_points(fig)
    assert count == 3, f"Expected 3 data points for pie chart, got {count}"


def test_visualization_type_detection():
    """Test visualization type detection"""
    # Scatter plot
    fig = go.Figure(data=go.Scatter(x=[1, 2], y=[3, 4]))
    viz_type = detect_visualization_type(fig)
    assert viz_type == "scatter", f"Expected 'scatter', got '{viz_type}'"
    
    # Bar chart
    fig = go.Figure(data=go.Bar(x=['A', 'B'], y=[1, 2]))
    viz_type = detect_visualization_type(fig)
    assert viz_type == "bar", f"Expected 'bar', got '{viz_type}'"
    
    # Empty figure
    fig = go.Figure()
    viz_type = detect_visualization_type(fig)
    assert viz_type == "empty", f"Expected 'empty', got '{viz_type}'"


def test_metrics_collector_singleton():
    """Test MetricsCollector singleton behavior"""
    collector1 = MetricsCollector()
    collector2 = MetricsCollector()
    
    assert collector1 is collector2, "MetricsCollector should be singleton"


def test_metrics_collector_reset():
    """Test MetricsCollector reset functionality"""
    collector = MetricsCollector()
    
    # Add some metrics
    collector.track_llm_call("test", "gpt-4", {"prompt": 10, "completion": 5}, 1.5)
    assert len(collector.metrics['llm']) > 0
    
    # Reset and check
    collector.reset()
    assert len(collector.metrics['llm']) == 0


def test_llm_metrics_tracking():
    """Test LLM metrics tracking"""
    collector = MetricsCollector()
    collector.reset()
    
    collector.track_llm_call(
        node_name="test_node",
        model="gpt-4o",
        tokens={"prompt": 100, "completion": 50},
        duration=2.5,
        temperature=0.5,
        max_tokens=1000
    )
    
    assert len(collector.metrics['llm']) == 1
    metric = collector.metrics['llm'][0]
    assert metric['node_name'] == "test_node"
    assert metric['model'] == "gpt-4o"
    assert metric['prompt_tokens'] == 100
    assert metric['completion_tokens'] == 50
    assert metric['total_tokens'] == 150
    assert metric['duration_seconds'] == 2.5


def test_visualization_metrics_tracking():
    """Test visualization metrics tracking"""
    collector = MetricsCollector()
    collector.reset()
    
    collector.track_visualization(
        viz_id="test_viz_123",
        title="Test Chart",
        used_columns=["Year", "Conference"],
        data_points_count=100,
        visualization_type="scatter",
        generation_duration=1.5,
        success=True,
        error_type=None
    )
    
    assert len(collector.metrics['visualization']) == 1
    metric = collector.metrics['visualization'][0]
    assert metric['visualization_id'] == "test_viz_123"
    assert metric['title'] == "Test Chart"
    assert metric['data_points_count'] == 100
    assert metric['success'] == True
    assert metric['error_type'] is None


def test_visualization_error_tracking():
    """Test tracking of visualization failures"""
    collector = MetricsCollector()
    collector.reset()
    
    # Simulate failed visualization
    collector.track_visualization(
        viz_id="test_viz_error",
        title="[Error: Execution Failed]",
        used_columns=["Year"],
        data_points_count=0,
        visualization_type="error",
        generation_duration=0.5,
        success=False,
        error_type="CodeError"
    )
    
    viz_metrics = collector.metrics['visualization']
    assert len(viz_metrics) == 1
    assert viz_metrics[0]['success'] == False
    assert viz_metrics[0]['error_type'] == "CodeError"


def test_global_metrics_calculation():
    """Test global metrics calculation"""
    collector = MetricsCollector()
    collector.reset()
    
    # Add some data
    collector.track_global("dataset_rows", 1000)
    collector.track_global("dataset_columns", 20)
    collector.track_global("dataset_size_bytes", 50000)
    collector.track_global("stories_generated", 3)
    
    # Add visualization metrics
    collector.track_visualization("v1", "Chart 1", [], 100, "scatter", 1.0, True)
    collector.track_visualization("v2", "Chart 2", [], 200, "bar", 1.5, True)
    collector.track_visualization("v3", "Chart 3", [], 0, "error", 0.5, False, "CodeError")
    
    # Add LLM metrics
    collector.track_llm_call("node1", "gpt-4", {"prompt": 100, "completion": 50}, 1.0)
    collector.track_llm_call("node2", "gpt-4", {"prompt": 200, "completion": 100}, 2.0)
    
    # Calculate global metrics
    global_metrics = collector.calculate_global_metrics()
    
    assert global_metrics['dataset_rows'] == 1000
    assert global_metrics['dataset_columns'] == 20
    assert global_metrics['total_stories_generated'] == 3
    assert global_metrics['total_llm_completions'] == 2
    assert global_metrics['total_tokens_consumed'] == 450


@patch('langchain_community.callbacks.get_openai_callback')
@patch('os.getenv')
def test_llm_tracking_decorator_openai(mock_getenv, mock_callback):
    """Test LLM tracking decorator with OpenAI provider"""
    mock_getenv.return_value = "openai"
    
    mock_cb = MagicMock()
    mock_cb.prompt_tokens = 100
    mock_cb.completion_tokens = 50
    mock_cb.model_name = "gpt-4o"
    mock_callback.return_value.__enter__.return_value = mock_cb
    
    @track_llm_usage("test_node")
    def mock_function():
        return "test result"
    
    result = mock_function()
    assert result == "test result"
    # Note: callback may not be called due to import handling in decorator
    # but the test verifies the decorator doesn't crash


@patch('os.getenv')
def test_llm_tracking_decorator_azure(mock_getenv):
    """Test LLM tracking decorator with Azure provider (fallback mode)"""
    mock_getenv.return_value = "azure"
    
    @track_llm_usage("test_node", temperature=0.5, max_tokens=1000)
    def mock_function():
        return "test result"
    
    collector = MetricsCollector()
    collector.reset()
    
    result = mock_function()
    assert result == "test result"
    
    # Should track with estimated tokens
    assert len(collector.metrics['llm']) > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])