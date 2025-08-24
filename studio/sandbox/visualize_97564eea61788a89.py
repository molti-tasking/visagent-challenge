import math
import re
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import networkx as nx
import wordcloud


def visualize(df: pd.DataFrame) -> tuple[str, go.Figure]:
    # Extract the relevant columns
    author_column = 'AuthorNames-Deduped'
    aminer_citation_column = 'AminerCitationCount'
    crossref_citation_column = 'CitationCount_CrossRef'
    
    # Calculate the number of authors for each paper
    df['NumberOfAuthors'] = df[author_column].apply(
        lambda x: len(x.split(';')) if isinstance(x, str) else np.nan
    )
    
    # Calculate the average citation count from both sources
    df['AverageCitationCount'] = df[[aminer_citation_column, crossref_citation_column]].mean(axis=1)
    
    # Create a scatter plot
    fig = px.scatter(
        df,
        x='NumberOfAuthors',
        y='AverageCitationCount',
        title='Correlation Between Number of Authors and Citation Counts',
        labels={'NumberOfAuthors': 'Number of Authors', 'AverageCitationCount': 'Average Citation Count'},
        trendline='ols'
    )
    
    return "Correlation Between Number of Authors and Citation Counts", fig
