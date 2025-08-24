import math
import re
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import networkx as nx
import wordcloud


def visualize(df: pd.DataFrame) -> tuple[str, go.Figure]:
    # Group the data by 'Year' and 'Conference' and count the number of papers
    publication_counts = df.groupby(['Year', 'Conference']).size().reset_index(name='Count')
    
    # Create a line plot using Plotly Express
    fig = px.line(publication_counts, x='Year', y='Count', color='Conference',
                  title='Annual Publication Count by Conference',
                  labels={'Count': 'Number of Papers', 'Year': 'Year'},
                  markers=True)
    
    # Return the title and the figure
    return "Annual Publication Count by Conference", fig
