"""Analyzers for extracting metrics from visualizations."""

import plotly.graph_objects as go
from typing import Dict, Any
import pandas as pd
import os


def count_data_points(figure: go.Figure) -> int:
    """Count the total number of data points in a Plotly figure.
    
    Args:
        figure: Plotly figure object
        
    Returns:
        Total number of data points across all traces
    """
    if not figure or not hasattr(figure, 'data'):
        return 0
    
    total_points = 0
    
    for trace in figure.data:
        # Scatter, line, and bar charts use x,y coordinates
        if hasattr(trace, 'x') and trace.x is not None:
            total_points += len(trace.x)
        elif hasattr(trace, 'y') and trace.y is not None:
            # Some charts only have y data (e.g., histograms)
            total_points += len(trace.y)
        # Pie and donut charts use 'values'
        elif hasattr(trace, 'values') and trace.values is not None:
            total_points += len(trace.values)
        # Heatmaps and surface plots use z matrix
        elif hasattr(trace, 'z') and trace.z is not None:
            if isinstance(trace.z, (list, tuple)):
                total_points += sum(len(row) if isinstance(row, (list, tuple)) else 1 
                                  for row in trace.z)
            else:
                total_points += 1
        # 3D scatter plots
        elif hasattr(trace, 'x') and hasattr(trace, 'y') and hasattr(trace, 'z'):
            if trace.x is not None:
                total_points += len(trace.x)
        # Box plots
        elif hasattr(trace, 'y') and trace.y is not None and trace.type == 'box':
            total_points += len(trace.y)
        # Violin plots
        elif hasattr(trace, 'y') and trace.y is not None and trace.type == 'violin':
            total_points += len(trace.y)
    
    return max(total_points, 0)


def detect_visualization_type(figure: go.Figure) -> str:
    """Detect the primary visualization type from a Plotly figure.
    
    Args:
        figure: Plotly figure object
        
    Returns:
        String describing the visualization type
    """
    if not figure or not hasattr(figure, 'data') or len(figure.data) == 0:
        return "empty"
    
    # Get the type of the first trace (usually defines the chart type)
    first_trace = figure.data[0]
    trace_type = getattr(first_trace, 'type', 'unknown')
    
    # Map Plotly trace types to readable names
    type_mapping = {
        'scatter': 'scatter',
        'scattergl': 'scatter',
        'bar': 'bar',
        'histogram': 'histogram',
        'box': 'box',
        'violin': 'violin',
        'heatmap': 'heatmap',
        'contour': 'contour',
        'pie': 'pie',
        'scatter3d': '3d-scatter',
        'surface': 'surface',
        'mesh3d': '3d-mesh',
        'line': 'line',
        'area': 'area',
        'candlestick': 'candlestick',
        'ohlc': 'ohlc',
        'waterfall': 'waterfall',
        'funnel': 'funnel',
        'funnelarea': 'funnel-area',
        'indicator': 'indicator',
        'scattergeo': 'geo-scatter',
        'choropleth': 'choropleth',
        'scattermapbox': 'mapbox-scatter',
        'densitymapbox': 'mapbox-density',
        'sankey': 'sankey',
        'treemap': 'treemap',
        'sunburst': 'sunburst',
        'icicle': 'icicle',
        'parcats': 'parallel-categories',
        'parcoords': 'parallel-coordinates',
        'carpet': 'carpet',
        'scattercarpet': 'carpet-scatter',
        'contourcarpet': 'carpet-contour',
        'scatterpolar': 'polar-scatter',
        'scatterpolargl': 'polar-scatter',
        'barpolar': 'polar-bar'
    }
    
    viz_type = type_mapping.get(trace_type, trace_type)
    
    # Check if it's a multi-trace chart
    if len(figure.data) > 1:
        # Check if all traces are the same type
        all_same = all(getattr(t, 'type', None) == trace_type for t in figure.data)
        if all_same:
            viz_type = f"multi-{viz_type}"
        else:
            viz_type = f"mixed-{viz_type}"
    
    return viz_type


def analyze_visualization_complexity(figure: go.Figure) -> Dict[str, Any]:
    """Analyze the complexity and characteristics of a visualization.
    
    Args:
        figure: Plotly figure object
        
    Returns:
        Dictionary with complexity metrics
    """
    if not figure:
        return {
            'trace_count': 0,
            'data_points': 0,
            'has_annotations': False,
            'has_shapes': False,
            'has_images': False,
            'has_3d': False,
            'has_subplots': False,
            'complexity_score': 0
        }
    
    trace_count = len(figure.data) if hasattr(figure, 'data') else 0
    data_points = count_data_points(figure)
    
    layout = figure.layout if hasattr(figure, 'layout') else None
    
    has_annotations = bool(layout and hasattr(layout, 'annotations') and layout.annotations)
    has_shapes = bool(layout and hasattr(layout, 'shapes') and layout.shapes)
    has_images = bool(layout and hasattr(layout, 'images') and layout.images)
    
    # Check for 3D traces
    has_3d = any(
        getattr(trace, 'type', '').endswith('3d') or 
        (hasattr(trace, 'z') and trace.z is not None)
        for trace in figure.data
    ) if hasattr(figure, 'data') else False
    
    # Check for subplots
    has_subplots = bool(
        layout and 
        (hasattr(layout, 'xaxis2') or hasattr(layout, 'yaxis2') or 
         hasattr(layout, 'geo') or hasattr(layout, 'mapbox'))
    )
    
    # Calculate complexity score (0-10 scale)
    complexity_score = min(10, (
        min(5, trace_count) +  # Up to 5 points for traces
        min(2, data_points / 1000) +  # Up to 2 points for data volume
        (1 if has_annotations else 0) +
        (1 if has_shapes else 0) +
        (1 if has_3d else 0) +
        (1 if has_subplots else 0)
    ))
    
    return {
        'trace_count': trace_count,
        'data_points': data_points,
        'has_annotations': has_annotations,
        'has_shapes': has_shapes,
        'has_images': has_images,
        'has_3d': has_3d,
        'has_subplots': has_subplots,
        'complexity_score': round(complexity_score, 2)
    }


def calculate_dataset_metrics(dataset_path: str) -> Dict[str, Any]:
    """Calculate metrics about the input dataset.
    
    Args:
        dataset_path: Path to the CSV dataset file
        
    Returns:
        Dictionary with dataset metrics
    """
    if not os.path.exists(dataset_path):
        return {
            'rows': 0,
            'columns': 0,
            'size_bytes': 0,
            'columns_list': [],
            'error': 'Dataset file not found'
        }
    
    try:
        file_size = os.path.getsize(dataset_path)
        df = pd.read_csv(dataset_path)
        
        return {
            'rows': len(df),
            'columns': len(df.columns),
            'size_bytes': file_size,
            'columns_list': df.columns.tolist(),
            'size_mb': round(file_size / (1024 * 1024), 2),
            'memory_usage_mb': round(df.memory_usage(deep=True).sum() / (1024 * 1024), 2)
        }
    except Exception as e:
        return {
            'rows': 0,
            'columns': 0,
            'size_bytes': 0,
            'columns_list': [],
            'error': str(e)
        }
