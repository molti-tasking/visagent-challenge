import math
import re
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import networkx as nx
import wordcloud


def visualize(df: pd.DataFrame) -> tuple[str, go.Figure]:
    # Fill NaN values in 'Award' with 'No Award' for easier processing
    df['Award'] = df['Award'].fillna('No Award')

    # Create a new column 'Has Award' to indicate if a paper has any award
    df['Has Award'] = df['Award'].apply(lambda x: 'No Award' if x == 'No Award' else 'Has Award')

    # Calculate average downloads for papers with and without awards
    avg_downloads = df.groupby('Has Award')['Downloads_Xplore'].mean().reset_index()

    # Create a bar chart
    fig = px.bar(avg_downloads, x='Has Award', y='Downloads_Xplore',
                 title='Award Impact on Download Metrics',
                 labels={'Downloads_Xplore': 'Average Downloads', 'Has Award': 'Award Status'},
                 text='Downloads_Xplore')

    # Update layout for better readability
    fig.update_traces(texttemplate='%{text:.2s}', textposition='outside')
    fig.update_layout(uniformtext_minsize=8, uniformtext_mode='hide')

    return "Award Impact on Download Metrics", fig
