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

    # Create a new column 'Has_Award' to indicate if a paper has received any award
    df['Has_Award'] = df['Award'].apply(lambda x: 0 if x == '' else 1)

    # Group by 'Has_Award' and calculate the mean of 'Downloads_Xplore'
    download_stats = df.groupby('Has_Award')['Downloads_Xplore'].mean().reset_index()

    # Map 'Has_Award' to more descriptive labels
    download_stats['Has_Award'] = download_stats['Has_Award'].map({0: 'No Award', 1: 'Has Award'})

    # Create a bar chart using Plotly
    fig = px.bar(download_stats, x='Has_Award', y='Downloads_Xplore',
                 labels={'Downloads_Xplore': 'Average Downloads', 'Has_Award': 'Award Status'},
                 title='Average Downloads by Award Status')

    # Return the title and the figure
    return "Correlation Between Awards and Download Frequency", fig
