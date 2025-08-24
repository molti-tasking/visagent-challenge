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

    # Create a column for each award type
    award_types = ['BP', 'HM', 'TT', 'BA', 'BCS', 'No Award']
    for award in award_types:
        df[award] = df['Award'].apply(lambda x: award in x)

    # Group by Year and Award type, then calculate mean citation counts
    grouped = df.groupby('Year').agg({
        'AminerCitationCount': 'mean',
        'CitationCount_CrossRef': 'mean',
        **{award: 'sum' for award in award_types}
    }).reset_index()

    # Create a figure with subplots for each award type
    fig = go.Figure()

    for award in award_types:
        # Filter years where the award was given
        years_with_award = grouped[grouped[award] > 0]

        # Add trace for AminerCitationCount
        fig.add_trace(go.Scatter(
            x=years_with_award['Year'],
            y=years_with_award['AminerCitationCount'],
            mode='lines+markers',
            name=f'Aminer - {award}',
            line=dict(shape='linear')
        ))

        # Add trace for CitationCount_CrossRef
        fig.add_trace(go.Scatter(
            x=years_with_award['Year'],
            y=years_with_award['CitationCount_CrossRef'],
            mode='lines+markers',
            name=f'CrossRef - {award}',
            line=dict(shape='linear', dash='dash')
        ))

    # Update layout
    fig.update_layout(
        title='Award Impact on Citation Metrics Over Time',
        xaxis_title='Year',
        yaxis_title='Average Citation Count',
        legend_title='Citation Source and Award Type',
        template='plotly'
    )

    return "Award Impact on Citation Metrics Over Time", fig
