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
    return f"""You are a data analyst, specialized in visualizing data.
You are provided with the description of a dataset in JSON format.
In the dataset description JSON, in "data_columns", whenever there is a contradiction between description and notes, notes are correct.
You are also provided with a proposed visualizations in JSON format.
This file contains an object that corresponds to a proposed visualization with the following properties:
- title (string): The title of the visualization.
- description (string): What question(s) the visualization will answer.
- used_columns (list[string]): A list with the names of the dataset columns to be used to implement the visualization. The names are case sensitive, as found in dataset_description.json->data_columns->name.
Your task is to implement the proposed visalization using python.
Assume the following imports have been done and do not import anything extra:
{chart_code_imports_serialized}
Your implementation should include a function with the following signature: def visualize(df: pd.DataFrame) -> tuple[str, go.Figure].
You can define helper functions if you want.
Your output should include only function(s) implementations.
Do not assume access to any files.
The function takes as input the dataset and outputs a visualization title and a figure.
The code should not raise any exception.

Dataset description in JSON format:
{dataset_description_serialized}

Proposed visualization in JSON format:
{visualization_proposal_serialized}"""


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
    model = get_llm(temperature=0)
    chart_code_message = model.invoke([
        SystemMessage(content=get_chart_code_generation_prompt(visualization_idea)),
    ])
    assert isinstance(chart_code_message, AIMessage)
    chart_code = get_code_from_llm_response_str(chart_code_message.content)
    return chart_code
