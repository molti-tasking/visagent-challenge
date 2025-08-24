from pydantic import BaseModel
from langchain_core.messages import SystemMessage

from helpers import get_llm
from models import StoryIdea
from utils import load_dataset_description_serialized


dataset_description_serialized = load_dataset_description_serialized(used_columns=None, columns_only=True)


class StoriesIdeasContainer(BaseModel):
    stories_ideas: list[StoryIdea]


def story_idea_generation_node(num_stories_ideas: int) -> list[StoryIdea]:
    print("story_idea_generation_node")

    prompt = f"""You are a data analysis planner.
You are provided with the description of a dataset in JSON format.
In the dataset description JSON, in "data_columns", whenever there is a contradiction between description and notes, notes are correct.
Your task is to propose {num_stories_ideas} stories that a data analysis team will explore later.
A story is a topic that can be analyzed using one or more visualizations on the dataset.
A story can correspond to a chapter in a data analysis report.
Propose stories that you predict to be insightful.
Make the stories have variety.
Your output should be in JSON format.
It should be a list of elements, each of which corresponds to a proposed story and is an object with the following properties:
- title (string): The title of the story.

Dataset description in JSON format:
{dataset_description_serialized}"""

    stories_ideas_container = get_llm(temperature=0).with_structured_output(StoriesIdeasContainer).invoke([SystemMessage(content=prompt)])
    assert isinstance(stories_ideas_container, StoriesIdeasContainer)
    return stories_ideas_container.stories_ideas
