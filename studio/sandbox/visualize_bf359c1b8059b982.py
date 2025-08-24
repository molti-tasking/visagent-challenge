import math
import re
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import networkx as nx
import wordcloud


def visualize(df: pd.DataFrame) -> tuple[str, go.Figure]:
    # Fill NaN values in 'Award' column with an empty string for easier processing
    df['Award'] = df['Award'].fillna('')

    # Split the awards into separate rows
    df_awards = df['Award'].str.split(';', expand=True).stack().reset_index(level=1, drop=True)
    df_awards.name = 'Award'

    # Join the split awards back to the original dataframe
    df = df.drop(columns=['Award']).join(df_awards)

    # Group by Year and Award to count the number of each award type per year
    award_counts = df.groupby(['Year', 'Award']).size().reset_index(name='Count')

    # Create a line plot for each award type
    fig = px.line(award_counts, x='Year', y='Count', color='Award',
                  title='Trends in Award-Winning Papers Over Time',
                  labels={'Count': 'Number of Awards', 'Year': 'Year', 'Award': 'Award Type'})

    return "Trends in Award-Winning Papers Over Time", fig
