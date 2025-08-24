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
    paper_counts_by_year = df.groupby('Year').size().reset_index(name='Paper Count')
    
    # Create a bar chart using Plotly
    fig = px.bar(paper_counts_by_year, x='Year', y='Paper Count', 
                 title='Annual Conference Paper Publications',
                 labels={'Paper Count': 'Number of Papers'},
                 template='plotly_white')
    
    # Return the title and the figure
    return "Annual Conference Paper Publications", fig
