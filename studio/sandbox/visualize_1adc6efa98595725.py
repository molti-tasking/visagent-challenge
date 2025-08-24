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

    # Create a new column 'Has_Award' to indicate if a paper has won any award
    df['Has_Award'] = df['Award'].apply(lambda x: 'Yes' if x else 'No')

    # Group by 'Has_Award' and calculate the mean of 'Downloads_Xplore'
    download_stats = df.groupby('Has_Award')['Downloads_Xplore'].mean().reset_index()

    # Create a bar chart using Plotly
    fig = px.bar(download_stats, x='Has_Award', y='Downloads_Xplore',
                 labels={'Has_Award': 'Has Award', 'Downloads_Xplore': 'Average Downloads'},
                 title='Average Downloads of Papers with and without Awards')

    # Return the title and the figure
    return "Correlation Between Awards and Download Frequency", fig
