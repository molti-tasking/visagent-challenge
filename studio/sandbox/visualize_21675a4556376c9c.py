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
    
    # Group by 'Has Award' and calculate the mean of 'Downloads_Xplore'
    download_stats = df.groupby('Has Award')['Downloads_Xplore'].mean().reset_index()
    
    # Create a bar chart
    fig = px.bar(download_stats, x='Has Award', y='Downloads_Xplore',
                 title='Correlation Between Awards and Download Frequency',
                 labels={'Downloads_Xplore': 'Average Downloads', 'Has Award': 'Award Status'},
                 text='Downloads_Xplore')
    
    # Update layout for better readability
    fig.update_traces(texttemplate='%{text:.2s}', textposition='outside')
    fig.update_layout(uniformtext_minsize=8, uniformtext_mode='hide')
    
    return "Correlation Between Awards and Download Frequency", fig
