import math
import re
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import networkx as nx
import wordcloud


def visualize(df: pd.DataFrame) -> tuple[str, go.Figure]:
    # Fill NaN values in 'Award' with empty strings for easier processing
    df['Award'] = df['Award'].fillna('')

    # Create a new column 'HasAward' to indicate if a paper has won any award
    df['HasAward'] = df['Award'].apply(lambda x: 1 if x != '' else 0)

    # Group by 'Conference' and calculate the number of award-winning papers
    award_counts = df.groupby('Conference')['HasAward'].sum().reset_index()

    # Calculate the average citation counts for each conference
    df['TotalCitations'] = df[['AminerCitationCount', 'CitationCount_CrossRef']].sum(axis=1, skipna=True)
    avg_citations = df.groupby('Conference')['TotalCitations'].mean().reset_index()

    # Merge the two dataframes on 'Conference'
    merged_df = pd.merge(award_counts, avg_citations, on='Conference')

    # Create a bar chart with Plotly
    fig = go.Figure()

    # Add bars for the number of award-winning papers
    fig.add_trace(go.Bar(
        x=merged_df['Conference'],
        y=merged_df['HasAward'],
        name='Number of Award-Winning Papers',
        marker_color='indigo'
    ))

    # Add a line for the average citation counts
    fig.add_trace(go.Scatter(
        x=merged_df['Conference'],
        y=merged_df['TotalCitations'],
        name='Average Citation Count',
        mode='lines+markers',
        marker_color='orange',
        yaxis='y2'
    ))

    # Update layout for dual y-axis
    fig.update_layout(
        title='Conference Popularity and Impact',
        xaxis_title='Conference',
        yaxis=dict(
            title='Number of Award-Winning Papers',
            titlefont=dict(color='indigo'),
            tickfont=dict(color='indigo')
        ),
        yaxis2=dict(
            title='Average Citation Count',
            titlefont=dict(color='orange'),
            tickfont=dict(color='orange'),
            overlaying='y',
            side='right'
        ),
        legend=dict(x=0.1, y=0.9),
        barmode='group'
    )

    return "Conference Popularity and Impact", fig
