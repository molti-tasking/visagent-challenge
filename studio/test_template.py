#!/usr/bin/env python
"""Test script to verify template rendering with metrics"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from models import Story, StoryPart, Visualization
from nodes.report_creation import report_creation_node
from metrics.collector import MetricsCollector
import plotly.graph_objects as go

# Setup metrics collector and add sample data
collector = MetricsCollector()
collector.reset()

# Track some sample metrics
collector.track_global("dataset_rows", 5000)
collector.track_global("dataset_columns", 12)
collector.track_global("dataset_size_bytes", 1024 * 1024 * 2)  # 2MB
collector.track_global("stories_generated", 2)
collector.track_global("total_runtime_seconds", 15.5)

# Track LLM usage
collector.track_llm_call(
    node_name="story_generation",
    model="gpt-4o",
    tokens={"prompt": 500, "completion": 200},
    duration=2.5
)
collector.track_llm_call(
    node_name="visualization_generation", 
    model="gpt-4o",
    tokens={"prompt": 300, "completion": 150},
    duration=1.8
)

# Create sample stories with visualizations
fig1 = go.Figure(data=go.Scatter(x=[1, 2, 3, 4], y=[10, 11, 12, 13]))
fig1.update_layout(title="Sample Chart 1", xaxis_title="X", yaxis_title="Y")

fig2 = go.Figure(data=go.Bar(x=['A', 'B', 'C'], y=[1, 3, 2]))
fig2.update_layout(title="Sample Chart 2", xaxis_title="Category", yaxis_title="Value")

stories = [
    Story(
        title="Test Story 1",
        parts=[
            StoryPart(
                intro_text="This is the introduction to the first visualization.",
                visualization=Visualization(
                    title="Trend Analysis",
                    figure=fig1,
                    caption="This chart shows a simple trend over time."
                )
            )
        ],
        conclusion="In conclusion, we can see a clear upward trend in the data."
    ),
    Story(
        title="Test Story 2", 
        parts=[
            StoryPart(
                intro_text="Here's an analysis of categorical data.",
                visualization=Visualization(
                    title="Category Comparison",
                    figure=fig2,
                    caption="Category B shows the highest value."
                )
            )
        ],
        conclusion="Category B is the clear leader in this comparison."
    )
]

# Generate the report
report_creation_node(stories)
print("✅ Test report generated successfully at output.html")
print("📊 Metrics have been included in the report")
print("\nTo view the report, run:")
print("  python -m http.server 8001")
print("  Then open http://localhost:8001/output.html")