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
    paper_counts = df.groupby(['Year', 'Conference']).size().reset_index(name='Paper Count')
    
    # Create a line plot using Plotly Express
    fig = px.line(
        paper_counts,
        x='Year',
        y='Paper Count',
        color='Conference',
        title='Conference-wise Paper Publication Trends',
        labels={'Paper Count': 'Number of Papers'},
        markers=True
    )
    
    # Return the title and the figure
    return "Conference-wise Paper Publication Trends", fig
