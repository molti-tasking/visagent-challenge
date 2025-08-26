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

    prompt = f"""You are a data analysis expert specializing in academic publication analysis.
You are analyzing the IEEE VIS Publications Dataset containing 35 years of visualization research papers (1990-2024).

The dataset contains information about:
- Conference tracks (SciVis, InfoVis, VAST, Vis)
- Publication metadata (titles, abstracts, authors, affiliations)
- Citation metrics (CrossRef and AMiner counts, internal references)
- Awards and recognition (Best Paper, Honorable Mentions, Test of Time)
- Download statistics from IEEE Xplore

Your task is to propose {num_stories_ideas} compelling data stories that reveal insights about:
1. Research trends and evolution in the visualization community
2. Collaboration patterns and influential contributors
3. Impact and citation dynamics
4. Emerging topics and future directions
5. Conference-specific characteristics and specializations

Each story should:
- Focus on a specific aspect of the VIS publication landscape
- Be answerable through data visualization and analysis
- Provide actionable insights for researchers and the community
- Have clear narrative potential with beginning, middle, and conclusion

Make the stories diverse in scope and analytical approach.

Dataset description in JSON format:
{dataset_description_serialized}"""

    stories_ideas_container = get_llm(node_name="story_idea_generation", temperature=0).with_structured_output(StoriesIdeasContainer).invoke([SystemMessage(content=prompt)])
    assert isinstance(stories_ideas_container, StoriesIdeasContainer)
    return stories_ideas_container.stories_ideas
