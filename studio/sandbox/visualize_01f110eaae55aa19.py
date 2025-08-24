import math
import re
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import networkx as nx
import wordcloud


def visualize(df: pd.DataFrame) -> tuple[str, go.Figure]:
    # Fill NaN values with 0 for citation counts
    df['AminerCitationCount'] = df['AminerCitationCount'].fillna(0)
    df['CitationCount_CrossRef'] = df['CitationCount_CrossRef'].fillna(0)
    
    # Calculate the average citation count for each year
    df['AverageCitationCount'] = (df['AminerCitationCount'] + df['CitationCount_CrossRef']) / 2
    avg_citation_per_year = df.groupby('Year')['AverageCitationCount'].mean().reset_index()
    
    # Create the line plot
    fig = px.line(avg_citation_per_year, x='Year', y='AverageCitationCount', 
                  title='Citation Trends Over Time',
                  labels={'AverageCitationCount': 'Average Citation Count'},
                  markers=True)
    
    return "Citation Trends Over Time", fig
