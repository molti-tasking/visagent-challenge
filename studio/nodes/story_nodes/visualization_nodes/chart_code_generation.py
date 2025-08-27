import json

from langchain_core.messages import AIMessage, SystemMessage, HumanMessage

from helpers import get_concise_llm
from models import VisualizationIdea
from utils import load_chart_code_imports_serialized


def get_chart_code_generation_prompt(visualization_idea: VisualizationIdea) -> tuple[SystemMessage, HumanMessage]:
    """Generate system and user messages for concise chart code generation."""
    chart_code_imports_serialized = load_chart_code_imports_serialized()
    visualization_proposal_dict = visualization_idea.model_dump(exclude={"used_columns"})
    visualization_proposal_serialized = json.dumps(visualization_proposal_dict, ensure_ascii=False, indent=4)
    
    # System message: Role definition, behavioral constraints, output format rules
    system_message = SystemMessage(content=f"""You are a Python/Plotly expert for IEEE VIS data visualization.
Role: Generate clean, efficient visualization code.

Requirements:
- Function signature MUST be: def visualize(df: pd.DataFrame) -> tuple[str, go.Figure]:
- Include type hints: pd.DataFrame for input, tuple[str, go.Figure] for output
- Handle NaN values gracefully
- Professional styling with clear labels
- No exceptions, include error handling
- Use keyword arguments for pandas methods (e.g., df.pivot(index=..., columns=..., values=...))

Available imports (already done, do not re-import):
{chart_code_imports_serialized}

Output: Clean Python code only.""")
    
    # User message: Specific task, input data, immediate instructions
    columns_str = ", ".join(visualization_idea.used_columns)
    user_message = HumanMessage(content=f"""Visualization: {visualization_idea.title}
Description: {visualization_idea.description}
Available columns (ONLY USE THESE): {columns_str}

Data context:
- IEEE VIS papers dataset
- CRITICAL: df only contains the columns listed above
- Do NOT use any columns not explicitly listed (like 'Year' if not in the list)
- Handle semicolon-separated authors if AuthorNames-Deduped is available
- Use CitationCount_CrossRef for citations if available
- Use keyword arguments for pandas methods to avoid FutureWarnings

IMPORTANT: Function signature must be exactly:
def visualize(df: pd.DataFrame) -> tuple[str, go.Figure]:
    # your implementation here
    return title, fig

Generate concise, working Plotly code:
{visualization_proposal_serialized}""")
    
    return system_message, user_message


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
    
    try:
        # Get system and user messages for concise code generation
        system_message, user_message = get_chart_code_generation_prompt(visualization_idea)
        
        # Use concise LLM configuration optimized for code generation
        model = get_concise_llm(
            node_name="chart_code_generation", 
            text_type="code",  # Higher token limit for code but lower temperature
            max_words=400  # Allow more words for code but still constrained
        )
        
        chart_code_message = model.invoke([system_message, user_message])
        assert isinstance(chart_code_message, AIMessage)
        
        chart_code = get_code_from_llm_response_str(chart_code_message.content)
        
        # Basic validation - ensure we have the required function signature
        if "def visualize(" not in chart_code:
            print("WARNING: Generated code missing required visualize function")
        
        print(f"Generated chart code length: {len(chart_code.split())} words")
        
        return chart_code
        
    except Exception as e:
        print(f"Error in concise chart code generation: {e}")
        # Fallback to basic code template
        fallback_code = f"""
def visualize(df):
    import plotly.express as px
    
    # Basic fallback visualization
    if len(df.columns) >= 2:
        fig = px.scatter(df, x=df.columns[0], y=df.columns[1], 
                        title="{visualization_idea.title}")
    else:
        fig = px.histogram(df, x=df.columns[0], 
                          title="{visualization_idea.title}")
    
    return "{visualization_idea.title}", fig
"""
        return fallback_code
