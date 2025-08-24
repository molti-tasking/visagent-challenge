import math
import re
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import networkx as nx
import wordcloud


def visualize(df: pd.DataFrame) -> tuple[str, go.Figure]:
    # Group the data by 'Conference' and 'Year' and count the number of papers for each combination
    publication_trends = df.groupby(['Conference', 'Year']).size().reset_index(name='Count')
    
    # Create a line plot using Plotly Express
    fig = px.line(publication_trends, x='Year', y='Count', color='Conference',
                  title='Conference-Specific Publication Trends',
                  labels={'Count': 'Number of Papers'},
                  markers=True)
    
    # Update layout for better visualization
    fig.update_layout(
        xaxis_title='Year',
        yaxis_title='Number of Papers',
        legend_title='Conference',
        template='plotly_white'
    )
    
    return "Conference-Specific Publication Trends", fig
