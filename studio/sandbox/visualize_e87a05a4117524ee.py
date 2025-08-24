import math
import re
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import networkx as nx
import wordcloud


def visualize(df: pd.DataFrame) -> tuple[str, go.Figure]:
    # Fill NaN in 'Award' with 'No Award' for easier grouping
    df['Award'] = df['Award'].fillna('No Award')
    
    # Create a new column to indicate if a paper has any award
    df['Has Award'] = df['Award'].apply(lambda x: 'No Award' if x == 'No Award' else 'Has Award')
    
    # Calculate mean citation counts for each award type and for no award
    citation_stats = df.groupby('Has Award').agg({
        'AminerCitationCount': 'mean',
        'CitationCount_CrossRef': 'mean'
    }).reset_index()
    
    # Create a bar chart
    fig = go.Figure()
    
    # Add bars for AminerCitationCount
    fig.add_trace(go.Bar(
        x=citation_stats['Has Award'],
        y=citation_stats['AminerCitationCount'],
        name='Aminer Citation Count',
        marker_color='indianred'
    ))
    
    # Add bars for CitationCount_CrossRef
    fig.add_trace(go.Bar(
        x=citation_stats['Has Award'],
        y=citation_stats['CitationCount_CrossRef'],
        name='CrossRef Citation Count',
        marker_color='lightsalmon'
    ))
    
    # Update layout
    fig.update_layout(
        title='Award Impact on Citation Metrics',
        xaxis_title='Award Status',
        yaxis_title='Average Citation Count',
        barmode='group'
    )
    
    return "Award Impact on Citation Metrics", fig
