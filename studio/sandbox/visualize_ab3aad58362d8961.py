import math
import re
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import networkx as nx
import wordcloud


def visualize(df: pd.DataFrame) -> tuple[str, go.Figure]:
    # Fill NaN values in 'Award' column with an empty string for easier processing
    df['Award'] = df['Award'].fillna('')

    # Create a new column 'Has_Award' to indicate whether a paper has received any award
    df['Has_Award'] = df['Award'].apply(lambda x: 'Yes' if x else 'No')

    # Group by 'Has_Award' and calculate the mean of 'Downloads_Xplore'
    download_stats = df.groupby('Has_Award')['Downloads_Xplore'].mean().reset_index()

    # Create a bar chart using Plotly
    fig = go.Figure(data=[
        go.Bar(
            x=download_stats['Has_Award'],
            y=download_stats['Downloads_Xplore'],
            text=download_stats['Downloads_Xplore'],
            textposition='auto'
        )
    ])

    # Update layout of the figure
    fig.update_layout(
        title='Correlation Between Awards and Download Frequency',
        xaxis_title='Has Award',
        yaxis_title='Average Downloads from IEEEXplore',
        template='plotly'
    )

    return "Correlation Between Awards and Download Frequency", fig
