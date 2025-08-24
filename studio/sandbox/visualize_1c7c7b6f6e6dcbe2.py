import math
import re
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import networkx as nx
import wordcloud


def visualize(df: pd.DataFrame) -> tuple[str, go.Figure]:
    # Fill NaN values in 'AuthorNames-Deduped' with empty strings for processing
    df['AuthorNames-Deduped'] = df['AuthorNames-Deduped'].fillna('')

    # Calculate the number of authors for each paper
    df['NumAuthors'] = df['AuthorNames-Deduped'].apply(lambda x: len(x.split(';')) if x else 0)

    # Calculate the average number of authors per conference
    avg_authors_per_conference = df.groupby('Conference')['NumAuthors'].mean().reset_index()

    # Calculate the average citation counts per conference
    avg_aminer_citations_per_conference = df.groupby('Conference')['AminerCitationCount'].mean().reset_index()
    avg_crossref_citations_per_conference = df.groupby('Conference')['CitationCount_CrossRef'].mean().reset_index()

    # Merge the dataframes to have a single dataframe for plotting
    merged_df = avg_authors_per_conference.merge(avg_aminer_citations_per_conference, on='Conference')
    merged_df = merged_df.merge(avg_crossref_citations_per_conference, on='Conference')

    # Create a bar plot for the average number of authors and citation counts
    fig = go.Figure()

    # Add bars for average number of authors
    fig.add_trace(go.Bar(
        x=merged_df['Conference'],
        y=merged_df['NumAuthors'],
        name='Average Number of Authors',
        marker_color='indigo'
    ))

    # Add bars for average Aminer citation count
    fig.add_trace(go.Bar(
        x=merged_df['Conference'],
        y=merged_df['AminerCitationCount'],
        name='Average Aminer Citation Count',
        marker_color='green'
    ))

    # Add bars for average CrossRef citation count
    fig.add_trace(go.Bar(
        x=merged_df['Conference'],
        y=merged_df['CitationCount_CrossRef'],
        name='Average CrossRef Citation Count',
        marker_color='orange'
    ))

    # Update layout
    fig.update_layout(
        title='Conference-wise Analysis of Author Collaboration and Citation Impact',
        xaxis_title='Conference',
        yaxis_title='Average Count',
        barmode='group'
    )

    return "Conference-wise Analysis of Author Collaboration and Citation Impact", fig
