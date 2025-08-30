"""
Generic prompt templates for data-driven analysis.
Generates prompts based on discovered dataset characteristics instead of hardcoded domain knowledge.
"""

from typing import List, Dict, Any
from langchain_core.messages import SystemMessage, HumanMessage
from .dataset_profiler import DatasetProfile

def story_ideas_prompt(profile: DatasetProfile, num_stories: int) -> tuple[SystemMessage, HumanMessage]:
    """Generate story idea prompts based on discovered data patterns."""
    
    # Build column context based on discovered types
    column_context_parts = []
    if profile.numeric_columns:
        column_context_parts.append(f"Numeric columns: {', '.join(profile.numeric_columns)}")
    if profile.categorical_columns:
        column_context_parts.append(f"Categorical columns: {', '.join(profile.categorical_columns)}")
    if profile.datetime_columns:
        column_context_parts.append(f"Date/time columns: {', '.join(profile.datetime_columns)}")
    if profile.text_columns:
        column_context_parts.append(f"Text columns: {', '.join(profile.text_columns)}")
    
    column_context = "\n".join(column_context_parts) if column_context_parts else "Mixed data types available"
    
    # Generate suggestions based on data patterns
    if profile.datetime_columns:
        focus_suggestions = "Consider time trends, seasonal patterns, evolution analysis, temporal relationships"
    elif len(profile.categorical_columns) > 2:
        focus_suggestions = "Consider category comparisons, distributions, cross-tabulations, segmentation analysis"
    elif len(profile.numeric_columns) > 2:
        focus_suggestions = "Consider correlations, statistical patterns, outlier analysis, numerical relationships"
    else:
        focus_suggestions = "Consider data distributions, summary statistics, pattern identification"

    # System message: Role definition, behavioral constraints, output format rules
    system_message = SystemMessage(content=f"""You are a data analysis expert specializing in automated data story generation.
Role: Generate focused research questions about patterns and insights in datasets.

Constraints:
- Each story title must be under 10 words.
- Stories must be answerable with available data columns.
- Focus on data-driven insights, patterns, and trends.
- Be domain-agnostic - work with any dataset type.

Output: JSON with concise, implementable story titles only.""")
    
    # User message: Specific task, input data, immediate instructions  
    user_message = HumanMessage(content=f"""Dataset: {profile.name}
Size: {profile.rows:,} rows × {profile.columns} columns

Column Structure:
{column_context}

Missing Data: {len(profile.missing_data_summary)} columns have missing values
Suggested Analysis Types: {', '.join(profile.suggested_story_types)}

Task: Generate {num_stories} distinct data story ideas for this dataset.
Focus Areas: {focus_suggestions}

Requirements:
- Stories must be answerable with the available columns listed above.
- Each title under 10 words.
- Focus on patterns, trends, relationships discoverable in the data.
- Be specific to the data structure and types discovered.
- Ensure diverse analytical approaches.

Generate focused, actionable story titles for this specific dataset.""")
    
    return system_message, user_message


def visualization_ideas_prompt(profile: DatasetProfile, story_title: str, num_visualizations: int) -> tuple[SystemMessage, HumanMessage]:
    """Generate visualization idea prompts based on data structure and story context."""
    
    # Build visualization suggestions based on column types
    viz_suggestions = []
    if profile.datetime_columns and profile.numeric_columns:
        viz_suggestions.append("Time series: trends over time (line charts, area charts)")
    if profile.categorical_columns and profile.numeric_columns:
        viz_suggestions.append("Category comparisons: bar charts, box plots, violin plots")
    if len(profile.numeric_columns) >= 2:
        viz_suggestions.append("Relationships: scatter plots, correlation matrices")
    if profile.categorical_columns and len(profile.categorical_columns) >= 2:
        viz_suggestions.append("Cross-tabulations: heatmaps, grouped bar charts")
    if len(profile.numeric_columns) >= 3:
        viz_suggestions.append("Multi-dimensional: bubble charts, parallel coordinates")
    
    # Default suggestions if no specific patterns
    if not viz_suggestions:
        viz_suggestions.append("Distributions: histograms, bar charts, summary statistics")
    
    # System message
    system_message = SystemMessage(content="""You are a data visualization expert for automated chart generation.
Role: Design complementary visualizations that tell a data story efficiently.

Constraints:
- Titles under 8 words.
- Descriptions under 15 words.
- Use standard chart types limited to line charts, bar charts, scatter plots, pie charts, heatmaps, bubble charts. The choice of chart types should be appropriate for the data types used.
- Must be implementable with Plotly.
- Only use columns that actually exist in the dataset.

Output: JSON with concise, implementable visualization specs only.""")
    
    # User message with data context
    available_columns = (profile.numeric_columns + profile.categorical_columns + 
                        profile.datetime_columns + profile.text_columns)
    
    user_message = HumanMessage(content=f"""Story: {story_title}
Dataset: {profile.name} ({profile.rows:,} rows)

Task: Design {num_visualizations} visualizations for this story.

Available Columns: {', '.join(available_columns)}
Column Types:
- Numeric: {', '.join(profile.numeric_columns) if profile.numeric_columns else 'None'}
- Categorical: {', '.join(profile.categorical_columns) if profile.categorical_columns else 'None'}
- Date/Time: {', '.join(profile.datetime_columns) if profile.datetime_columns else 'None'}
- Text: {', '.join(profile.text_columns) if profile.text_columns else 'None'}

Goal: Maximum insight with minimum complexity.

Visualization Types to Consider:
{chr(10).join(f"- {suggestion}" for suggestion in viz_suggestions)}

Requirements:
- Each visualization should answer one specific question about the story topic.
- Only use columns that exist in the dataset (listed above).
- Use standard chart types limited to line charts, bar charts, scatter plots, pie charts, heatmaps, bubble charts. The choice of chart types should be appropriate for the data types used.
- Build complementary views that together tell the complete story.""")
    
    return system_message, user_message


def chart_code_generation_prompt(profile: DatasetProfile, visualization_idea: Dict[str, Any], 
                                 used_columns: List[str]) -> tuple[SystemMessage, HumanMessage]:
    """Generate chart code prompts adapted to dataset characteristics."""
    
    # Build data context based on actual columns
    data_context_parts = [
        f"Dataset: {profile.name} with {profile.rows:,} rows",
        "CRITICAL: df only contains the columns listed in 'Available columns'",
        "Do NOT use any columns not explicitly listed"
    ]
    
    # Add column-specific guidance
    if any(col in used_columns for col in profile.datetime_columns):
        data_context_parts.append("- Handle date/time columns appropriately (parsing, formatting)")
    if any(col in used_columns for col in profile.categorical_columns):
        data_context_parts.append("- Handle categorical data (string values, limited categories)")
    if any(col in used_columns for col in profile.numeric_columns):
        data_context_parts.append("- Handle numeric data (potential NaN values, outliers)")
    if profile.missing_data_summary:
        data_context_parts.append("- Handle missing values gracefully (use fillna() or dropna() as appropriate)")
    
    # System message
    system_message = SystemMessage(content="""You are a Python/Plotly expert for automated data visualization.
Role: Generate clean, efficient visualization code for any dataset.

Requirements:
- Function signature MUST be: def visualize(df: pd.DataFrame) -> tuple[str, go.Figure]:
- Include type hints: pd.DataFrame for input, tuple[str, go.Figure] for output
- Handle NaN values gracefully
- Professional styling with clear labels
- No exceptions, include error handling
- Use keyword arguments for pandas methods (e.g., df.pivot(index=..., columns=..., values=...))

Output: Clean Python code only.""")
    
    # User message with specific context
    user_message = HumanMessage(content=f"""Visualization: {visualization_idea.get('title', 'Data Visualization')}
Description: {visualization_idea.get('description', 'Analyze data patterns')}
Available columns (ONLY USE THESE): {', '.join(used_columns)}

Data Context:
{chr(10).join(data_context_parts)}

Sample Data Context:
{_format_sample_data(profile, used_columns)}

IMPORTANT: Function signature must be exactly:
def visualize(df: pd.DataFrame) -> tuple[str, go.Figure]:
    # your implementation here
    return title, fig

Generate clean, working Plotly code that creates an insightful visualization using only the specified columns.

Chart style rules:
Layout
- Use a clean, white background.
Fonts
- Font: Arial, sans-serif.
- Title text size must be 20
- Text size must be at least 14
- Center title horizontally at the top. Exception: for pie charts you must position the title at the top-left.
Colors
- Font color must be black
- Use this specific color palette: ["#FBB4AE","#B3CDE3","#CCEBC5","#DECBE4","#FED9A6","#FFFFCC","#E5D8BD","#FDDAEC","#F2F2F2"]. You must use different colours for different categories/series.
- Solid colors, no borders around bars/markers.
- Opacity = 1 (fully solid). Exception: scatterplots must use opacity=0.7.
Legend
- Place legend below the chart, centered, in horizontal orientation.
- No border.
Bar Chart Only Specifics:
- Descending order for bars (highest value at top/left).
- Use a stacked bar chart when categories share the same overall scale to compare both their total size and the contribution of sub-groups within them.
Pie Chart Only Specifics:
- Use a pie chart only when showing parts of a whole, with few categories, and the proportions add up to 100%.
Write code to rotate horizontal axis ticks by 30 degrees if horizontal axis label text exceeds 10 characters.
Limit the number of legend categories to no more than 10 to maintain readability. Pick top 10 categories by frequency if needed or aggregate data.
Use a maximum of 3 decimal places. If more exist, round.
If the independent variable is of continuous nature (like years), use line graph.
""")
    
    return system_message, user_message

def chart_analysis_generation_prompt(title, caption, figure) -> tuple[SystemMessage, HumanMessage]:
    """Generate chart analysis prompts based on data used in visualization."""
    
    # Parse data points from figure
    data_points = []
    for trace in figure.data:
        trace_dict = trace.to_plotly_json()
        data_points.append(trace_dict)
    dp_textified = "\n".join(str(item) for item in data_points)
    # System message
    system_message = SystemMessage(content="""You are a data analysis expert specializing in chart interpretation.
Role: Generate concise, insightful captions explaining what a chart reveals about the data.""")
    
    # User message
    
    user_message = HumanMessage(content=f"""You are an expert data analyst. You should write a one-paragraph analysis of a chart by analyzing its data. Since you only get one paragraph, only the most insightful information should be included. Do not refer to colors or styles in the chart, only the data itself.

Chart Title: {title}

Chart Caption: {caption}

Chart Data to Analyze: {dp_textified}""")
    
    return system_message, user_message

def story_curation_prompt(story_title: str, 
                         visualization_titles: List[str], visualization_analyses: List[str]) -> tuple[SystemMessage, HumanMessage]:
    """Generate story curation prompts for generic storytelling."""
    
    # System message
    system_message = SystemMessage(content="""You are an expert data storytelling editor at a top media company.
Role: Create impactful narratives by connecting visualizations into a coherent story.

Constraints:
- Use precise, data-driven language
- One paragraph conclusion

Output: JSON format""")
    
    # User message
    vis_list = "\n".join([f"{i+1}. Visualization Title: '{title}', visualization_narrative: '{analysis}'" for i, (title, analysis) in enumerate(zip(visualization_titles, visualization_analyses))])

    user_message = HumanMessage(content=f"""Story Title: {story_title}

Visualizations:
{vis_list}

Task: 
- Generate an impactful narrative by connecting these visualizations into a coherent story with smoother flow and natural transitions. You need to achieve this by editing the provided visualization_narratives without altering their meaning, using subtle transitions to connect them.
- Write an insightful conclusion that covers the most significant insights from the visualizations.

Requirements:
- Do not alter the visualization_narratives meanings, you should only make linguistic changes for coherence between visualizations. Examples of linguistic changes include linking phrases and transitions (example: First, second, third).

Focus on data-driven insights rather than domain assumptions - let the data tell its own story.""")
    
    return system_message, user_message


def _format_sample_data(profile: DatasetProfile, used_columns: List[str]) -> str:
    """Format sample data for context in prompts."""
    context_lines = []
    
    for col in used_columns[:5]:  # Limit to first 5 columns for brevity
        if col in profile.sample_data:
            sample_values = profile.sample_data[col][:3]  # First 3 values
            sample_str = ", ".join([str(v)[:20] for v in sample_values])  # Truncate long values
            context_lines.append(f"- {col}: {sample_str}...")
    
    return "\n".join(context_lines) if context_lines else "Sample data: Mixed data types"


def get_report_template_context(profile: DatasetProfile) -> Dict[str, Any]:
    """Generate context for report template rendering."""
    return {
        'dataset_name': profile.name,
        'dataset_profile': {
            'rows': profile.rows,
            'columns': profile.columns,
            'numeric_columns': profile.numeric_columns,
            'categorical_columns': profile.categorical_columns,
            'datetime_columns': profile.datetime_columns,
            'text_columns': profile.text_columns,
            'processing_complexity': profile.processing_complexity,
            'missing_data_count': len(profile.missing_data_summary)
        }
    }