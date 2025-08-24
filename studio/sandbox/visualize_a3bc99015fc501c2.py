import math
import re
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import networkx as nx
import wordcloud


def visualize(df: pd.DataFrame) -> tuple[str, go.Figure]:
    # Group the data by 'Year' and count the number of papers for each year
    papers_per_year = df.groupby('Year').size().reset_index(name='Number of Papers')
    
    # Create a line plot using Plotly
    fig = px.line(papers_per_year, x='Year', y='Number of Papers', 
                  title='Annual Conference Paper Publications',
                  labels={'Number of Papers': 'Number of Papers Published'},
                  markers=True)
    
    # Return the title and the figure
    return "Annual Conference Paper Publications", fig
