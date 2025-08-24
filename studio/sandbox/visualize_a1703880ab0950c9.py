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

    # Create a new column 'Has Award' to indicate if a paper has won any award
    df['Has Award'] = df['Award'].apply(lambda x: 'No Award' if x == 'No Award' else 'Has Award')

    # Calculate average downloads for papers with and without awards
    avg_downloads = df.groupby('Has Award')['Downloads_Xplore'].mean().reset_index()

    # Create a bar chart
    fig = px.bar(avg_downloads, x='Has Award', y='Downloads_Xplore',
                 labels={'Downloads_Xplore': 'Average Downloads', 'Has Award': 'Award Status'},
                 title='Average Downloads of Papers with and without Awards')

    return "Correlation Between Awards and Download Frequency", fig
