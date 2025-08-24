import math
import re
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import networkx as nx
import wordcloud


def visualize(df: pd.DataFrame) -> tuple[str, go.Figure]:
    # Fill NaN values in 'Award' with an empty string for easier processing
    df['Award'] = df['Award'].fillna('')

    # Create a new column 'Has_Award' to indicate if a paper has won any award
    df['Has_Award'] = df['Award'].apply(lambda x: 0 if x == '' else 1)

    # Group by 'Has_Award' and calculate the mean of 'Downloads_Xplore'
    download_stats = df.groupby('Has_Award')['Downloads_Xplore'].mean().reset_index()

    # Map 'Has_Award' to more descriptive labels
    download_stats['Award_Status'] = download_stats['Has_Award'].map({0: 'No Award', 1: 'Has Award'})

    # Create a bar chart using Plotly
    fig = px.bar(download_stats, x='Award_Status', y='Downloads_Xplore',
                 title='Average Downloads by Award Status',
                 labels={'Downloads_Xplore': 'Average Downloads', 'Award_Status': 'Award Status'},
                 text='Downloads_Xplore')

    # Update layout for better readability
    fig.update_traces(texttemplate='%{text:.2s}', textposition='outside')
    fig.update_layout(uniformtext_minsize=8, uniformtext_mode='hide')

    return "Correlation Between Awards and Download Frequency", fig
