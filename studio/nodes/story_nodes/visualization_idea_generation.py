from pydantic import BaseModel
from langchain_core.messages import SystemMessage

from helpers import get_llm
from models import VisualizationIdea, StoryIdea
from utils import load_dataset_description_serialized


dataset_description_serialized = load_dataset_description_serialized(used_columns=None, columns_only=True)


class VisualizationsIdeasContainer(BaseModel):
    visualizations_ideas: list[VisualizationIdea]


def visualization_idea_generation_node(story_idea: StoryIdea, num_visualizations_ideas: int) -> list[VisualizationIdea]:
    print("visualization_idea_generation_node")

    prompt = f"""You are a data visualization planner.
You are provided with the description of a dataset in JSON format.
In the dataset description JSON, in "data_columns", whenever there is a contradiction between description and notes, notes are correct.

Your task is to propose {num_visualizations_ideas} visualizations that would fit under the topic "{story_idea.title}", that a data analysis team will implement later.
Propose visualizations that you predict to be insightful.
Make the visalizations have variety.
Your output should be in JSON format.
It should be a list of elements, each of which corresponds to a proposed visualization and is an object with the following properties:
- title (string): The title of the visualization.
- description (string): What question(s) the visualization will answer.
- used_columns (list[string]): A list with the names of the dataset columns to be used to implement the visualization. The names are case sensitive, as found in dataset_description.json->data_columns->name.

Dataset description in JSON format:
{dataset_description_serialized}"""

    model = get_llm(temperature=0)
    visualizations_ideas_container = model.with_structured_output(VisualizationsIdeasContainer).invoke([SystemMessage(content=prompt)])
    assert isinstance(visualizations_ideas_container, VisualizationsIdeasContainer)
    return visualizations_ideas_container.visualizations_ideas
