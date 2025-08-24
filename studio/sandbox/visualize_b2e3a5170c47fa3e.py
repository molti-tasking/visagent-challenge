import math
import re
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import networkx as nx
import wordcloud


def visualize(df: pd.DataFrame) -> tuple[str, go.Figure]:
    # Fill NaN in 'Award' with 'No Award' for easier processing
    df['Award'] = df['Award'].fillna('No Award')

    # Create a new column 'HasAward' to indicate if a paper has won any award
    df['HasAward'] = df['Award'].apply(lambda x: 'No Award' if x == 'No Award' else 'Has Award')

    # Group by Year and HasAward, then calculate mean citation counts
    grouped = df.groupby(['Year', 'HasAward']).agg({
        'AminerCitationCount': 'mean',
        'CitationCount_CrossRef': 'mean'
    }).reset_index()

    # Create a line plot for AminerCitationCount
    fig = go.Figure()

    # Add traces for each award status
    for award_status in grouped['HasAward'].unique():
        subset = grouped[grouped['HasAward'] == award_status]
        fig.add_trace(go.Scatter(
            x=subset['Year'],
            y=subset['AminerCitationCount'],
            mode='lines+markers',
            name=f'Aminer - {award_status}'
        ))
        fig.add_trace(go.Scatter(
            x=subset['Year'],
            y=subset['CitationCount_CrossRef'],
            mode='lines+markers',
            name=f'CrossRef - {award_status}'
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
