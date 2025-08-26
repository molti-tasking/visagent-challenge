import json

from langchain_core.messages import AIMessage, SystemMessage

from helpers import get_llm
from models import VisualizationIdea
from utils import load_dataset_description_serialized, load_chart_code_imports_serialized


def get_chart_code_generation_prompt(visualization_idea: VisualizationIdea) -> str:
    dataset_description_serialized = load_dataset_description_serialized(
        used_columns=visualization_idea.used_columns,
        columns_only=True,
    )
    chart_code_imports_serialized = load_chart_code_imports_serialized()
    visualization_proposal_dict = visualization_idea.model_dump(exclude={"used_columns"})
    visualization_proposal_serialized = json.dumps(visualization_proposal_dict, ensure_ascii=False, indent=4)
    return f"""You are a data visualization expert implementing charts for the IEEE VIS Publications Dataset analysis.

Your task is to implement the proposed visualization using Plotly in Python.

Available imports (already done, do not re-import):
{chart_code_imports_serialized}

Requirements:
1. Implement ONLY the function: def visualize(df: pd.DataFrame) -> tuple[str, go.Figure]
2. The DataFrame df contains ONLY the columns listed in used_columns
3. Handle NaN values appropriately (use dropna() or fillna() as needed)
4. Create clear, professional visualizations with:
   - Appropriate labels for axes
   - Informative hover text
   - Good color schemes (use plotly express colors when possible)
   - Proper layout settings for readability
5. Return a tuple of (title_string, plotly_figure)

Common patterns for this dataset:
- Group by Year for temporal analysis
- Group by Conference for comparative analysis
- Use CitationCount_CrossRef or AminerCitationCount for impact metrics
- Filter PaperType to 'C' or 'J' for archival papers only
- Handle author names carefully (semicolon-separated in AuthorNames-Deduped)

Error handling:
- Check for empty DataFrames after filtering
- Handle cases where groupby results in empty groups
- Ensure numeric columns are properly typed
- Never let the function raise exceptions

Dataset structure:
{dataset_description_serialized}

Visualization to implement:
{visualization_proposal_serialized}

Generate clean, efficient code that creates an insightful visualization."""


def get_code_from_llm_response_str(llm_response_str: str) -> str:
    llm_response_str = llm_response_str.strip()
    potential_prefix = "```python"
    potential_suffix = "```"
    if llm_response_str.startswith(potential_prefix) and llm_response_str.endswith(potential_suffix):
        llm_response_str = llm_response_str[len(potential_prefix):-len(potential_suffix)]
        llm_response_str = llm_response_str.strip()
    llm_response_str += "\n"
    return llm_response_str


def chart_code_generation_node(visualization_idea: VisualizationIdea) -> str:
    print("chart_code_generation_node")
    model = get_llm(node_name="chart_code_generation", temperature=0)
    chart_code_message = model.invoke([
        SystemMessage(content=get_chart_code_generation_prompt(visualization_idea)),
    ])
    assert isinstance(chart_code_message, AIMessage)
    chart_code = get_code_from_llm_response_str(chart_code_message.content)
    return chart_code
