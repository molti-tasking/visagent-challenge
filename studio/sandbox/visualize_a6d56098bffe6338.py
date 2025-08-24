import math
import re
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import networkx as nx
import wordcloud


def visualize(df: pd.DataFrame) -> tuple[str, go.Figure]:
    # Fill NaN values in 'AuthorNames-Deduped' with empty strings for processing
    df['AuthorNames-Deduped'] = df['AuthorNames-Deduped'].fillna('')

    # Calculate the number of authors per paper
    df['NumAuthors'] = df['AuthorNames-Deduped'].apply(lambda x: len(x.split(';')) if x else 0)

    # Calculate the average number of authors per year
    avg_authors_per_year = df.groupby('Year')['NumAuthors'].mean().reset_index()

    # Calculate the average citation count per year
    # We will use both AminerCitationCount and CitationCount_CrossRef, taking the maximum of the two for each paper
    df['MaxCitations'] = df[['AminerCitationCount', 'CitationCount_CrossRef']].max(axis=1)
    avg_citations_per_year = df.groupby('Year')['MaxCitations'].mean().reset_index()

    # Merge the two dataframes on 'Year'
    merged_df = pd.merge(avg_authors_per_year, avg_citations_per_year, on='Year', how='inner')

    # Create a secondary y-axis plot
    fig = go.Figure()

    # Add trace for average number of authors
    fig.add_trace(go.Scatter(
        x=merged_df['Year'],
        y=merged_df['NumAuthors'],
        mode='lines+markers',
        name='Average Number of Authors',
        line=dict(color='blue')
    ))

    # Add trace for average citation count
    fig.add_trace(go.Scatter(
        x=merged_df['Year'],
        y=merged_df['MaxCitations'],
        mode='lines+markers',
        name='Average Citation Count',
        line=dict(color='red'),
        yaxis='y2'
    ))

    # Update layout for secondary y-axis
    fig.update_layout(
        title='Trend of Author Collaboration Over Time and Its Impact on Citations',
        xaxis=dict(title='Year'),
        yaxis=dict(title='Average Number of Authors', titlefont=dict(color='blue'), tickfont=dict(color='blue')),
        yaxis2=dict(title='Average Citation Count', titlefont=dict(color='red'), tickfont=dict(color='red'),
                    overlaying='y', side='right'),
        legend=dict(x=0.1, y=0.9),
        template='plotly_white'
    )

    return "Trend of Author Collaboration Over Time and Its Impact on Citations", fig
