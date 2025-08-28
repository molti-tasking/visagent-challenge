from langchain_core.messages import AIMessage

from helpers import get_concise_llm
from models import VisualizationIdea
from utils import get_dataset_file_path
from utils.dataset_profiler import auto_profile_dataset
from utils.generic_prompts import chart_code_generation_prompt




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
        # Profile the dataset to understand its characteristics
        dataset_path = get_dataset_file_path()
        try:
            profile = auto_profile_dataset(dataset_path)
            print(f"Profiling dataset for chart generation: {profile.name}")
        except Exception as e:
            print(f"Error profiling dataset: {e}")
            # Create minimal fallback profile for chart generation
            profile = type('FallbackProfile', (), {
                'name': 'Dataset',
                'rows': 1000,
                'columns': len(visualization_idea.used_columns),
                'numeric_columns': [],
                'categorical_columns': [],
                'datetime_columns': [],
                'text_columns': [],
                'missing_data_summary': {},
                'sample_data': {col: ['sample'] for col in visualization_idea.used_columns}
            })()
        
        # Generate prompts using generic prompt templates based on dataset profile
        visualization_dict = {
            'title': visualization_idea.title,
            'description': visualization_idea.description
        }
        system_message, user_message = chart_code_generation_prompt(
            profile, 
            visualization_dict, 
            visualization_idea.used_columns
        )
        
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
