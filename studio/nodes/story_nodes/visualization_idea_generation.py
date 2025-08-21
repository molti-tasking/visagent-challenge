from langchain_core.messages import SystemMessage

from helpers import get_llm
from models import VisualizationProposals
from states import EmptyState, IdeaGenerationOutput, IdeaGenerationOutputState
from prompts.idea_generation import get_idea_generation_prompt


from prompts.utils import load_dataset_description_serialized


dataset_description_serialized = load_dataset_description_serialized(used_columns=None, columns_only=True) # JSON file

def visualization_idea_generation_node(story_idea) -> IdeaGenerationOutputState:
    prompt = f"""You are a data visualization planner.
    You are provided with the description of a dataset in JSON format.
    In the dataset description JSON, in "data_columns", whenever there is a contradiction between description and notes, notes are correct.
    
    Your task is to propose 20 visualizations that would fit under the topic "{story_idea[0]}", that a data analysis team will implement later.
    Propose visualizations that you predict to be insightful.
    Make the visalizations have variety.
    Your output should be in JSON format.
    It should be a list of elements, each of which corresponds to a proposed visualization and is an object with the following properties:
    - title (string): The title of the visualization.
    - description (string): What question(s) the visualization will answer.
    - instructions (string): Instructions to the data analysis team to generate the visalization, like what type of chart to use, what will the axes be, and if there are any special considerations when preparing the data for visualization that should be kept in mind.
    - used_columns (list[string]): A list with the names of the dataset columns to be used to implement the visualization. The names are case sensitive, as found in dataset_description.json->data_columns->name.

    Dataset description in JSON format:
    {dataset_description_serialized}"""

    print("Running visualization_idea_generation_node")
    model = get_llm(temperature=0)
    visualization_proposals = model.with_structured_output(VisualizationProposals).invoke([
        SystemMessage(content=prompt)
    ])
    return IdeaGenerationOutputState(idea_generation_output=IdeaGenerationOutput(
        visualization_proposals=visualization_proposals,
    ))
