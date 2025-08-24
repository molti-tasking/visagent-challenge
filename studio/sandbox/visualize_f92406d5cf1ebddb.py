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
    conference_trends = df.groupby(['Conference', 'Year']).size().reset_index(name='Number of Papers')
    
    # Create a line plot using Plotly Express
    fig = px.line(conference_trends, x='Year', y='Number of Papers', color='Conference',
                  title='Conference-Specific Publication Trends',
                  labels={'Number of Papers': 'Number of Papers Published'},
                  markers=True)
    
    # Update layout for better visualization
    fig.update_layout(title='Conference-Specific Publication Trends',
                      xaxis_title='Year',
                      yaxis_title='Number of Papers Published',
                      legend_title='Conference')
    
    return "Conference-Specific Publication Trends", fig
