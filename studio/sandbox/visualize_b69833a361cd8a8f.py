import math
import re
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import networkx as nx
import wordcloud


def visualize(df: pd.DataFrame) -> tuple[str, go.Figure]:
    # Extract relevant columns
    year_col = 'Year'
    award_col = 'Award'
    
    # Initialize a dictionary to count awards per year
    awards_per_year = {}
    
    # Iterate over the DataFrame rows
    for _, row in df.iterrows():
        year = row[year_col]
        awards = row[award_col]
        
        # Initialize the year in the dictionary if not present
        if year not in awards_per_year:
            awards_per_year[year] = 0
        
        # Count the number of awards for the year
        if isinstance(awards, str):
            # Count the number of awards by splitting the string
            awards_count = len(awards.split(';'))
            awards_per_year[year] += awards_count
    
    # Prepare data for plotting
    years = sorted(awards_per_year.keys())
    awards_count = [awards_per_year[year] for year in years]
    
    # Create a bar chart
    fig = go.Figure(data=[
        go.Bar(x=years, y=awards_count, marker_color='indigo')
    ])
    
    # Update layout
    fig.update_layout(
        title='Award-Winning Papers Over Time',
        xaxis_title='Year',
        yaxis_title='Number of Award-Winning Papers',
        template='plotly_white'
    )
    
    return "Award-Winning Papers Over Time", fig
