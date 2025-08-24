import math
import re
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import networkx as nx
import wordcloud


def visualize(df: pd.DataFrame) -> tuple[str, go.Figure]:
    # Fill NaN values with 0 for numerical operations
    df['AminerCitationCount'] = df['AminerCitationCount'].fillna(0)
    df['CitationCount_CrossRef'] = df['CitationCount_CrossRef'].fillna(0)
    df['Downloads_Xplore'] = df['Downloads_Xplore'].fillna(0)
    
    # Calculate the total number of citations by summing Aminer and CrossRef counts
    df['TotalCitations'] = df['AminerCitationCount'] + df['CitationCount_CrossRef']
    
    # Calculate the number of authors
    df['NumAuthors'] = df['AuthorNames-Deduped'].apply(lambda x: len(x.split(';')) if isinstance(x, str) else 0)
    
    # Calculate the number of internal references
    df['NumInternalReferences'] = df['InternalReferences'].apply(lambda x: len(set(x.split(';'))) if isinstance(x, str) else 0)
    
    # Create a scatter plot
    fig = px.scatter(
        df,
        x='NumAuthors',
        y='TotalCitations',
        size='Downloads_Xplore',
        color='NumInternalReferences',
        hover_data=['NumAuthors', 'NumInternalReferences', 'Downloads_Xplore'],
        labels={
            'NumAuthors': 'Number of Authors',
            'TotalCitations': 'Total Citations',
            'Downloads_Xplore': 'Downloads from Xplore',
            'NumInternalReferences': 'Number of Internal References'
        },
        title='Characteristics of Highly Cited Papers'
    )
    
    return "Characteristics of Highly Cited Papers", fig
