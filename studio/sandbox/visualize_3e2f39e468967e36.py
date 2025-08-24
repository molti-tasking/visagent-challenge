import math
import re
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import networkx as nx
import wordcloud


def visualize(df: pd.DataFrame) -> tuple[str, go.Figure]:
    # Fill NaN in 'Award' column with 'None' for easier processing
    df['Award'] = df['Award'].fillna('None')
    
    # Create a new column to indicate if a paper has won any award
    df['HasAward'] = df['Award'].apply(lambda x: 'Yes' if x != 'None' else 'No')
    
    # Group by Year and HasAward, then calculate mean citation counts
    grouped = df.groupby(['Year', 'HasAward']).agg({
        'AminerCitationCount': 'mean',
        'CitationCount_CrossRef': 'mean'
    }).reset_index()
    
    # Create a line plot for AminerCitationCount
    fig = go.Figure()
    
    # Add traces for AminerCitationCount
    for award_status in ['Yes', 'No']:
        subset = grouped[grouped['HasAward'] == award_status]
        fig.add_trace(go.Scatter(
            x=subset['Year'],
            y=subset['AminerCitationCount'],
            mode='lines+markers',
            name=f'Aminer - Award: {award_status}',
            line=dict(shape='linear')
        ))
    
    # Add traces for CitationCount_CrossRef
    for award_status in ['Yes', 'No']:
        subset = grouped[grouped['HasAward'] == award_status]
        fig.add_trace(go.Scatter(
            x=subset['Year'],
            y=subset['CitationCount_CrossRef'],
            mode='lines+markers',
            name=f'CrossRef - Award: {award_status}',
            line=dict(shape='linear', dash='dash')
        ))
    
    # Update layout
    fig.update_layout(
        title='Award Impact on Citation Metrics Over Time',
        xaxis_title='Year',
        yaxis_title='Average Citation Count',
        legend_title='Citation Source and Award Status',
        template='plotly'
    )
    
    return "Award Impact on Citation Metrics Over Time", fig
