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

    prompt = f"""You are a data visualization expert designing charts for academic publication analysis.
You are working with the IEEE VIS Publications Dataset (1990-2024) containing research papers from major visualization conferences.

Story Topic: {story_idea.title}

Your task is to design {num_visualizations_ideas} complementary visualizations that together tell a compelling story about this topic.

Consider these visualization types for academic data:
1. Time series: Show trends over years (line charts, area charts)
2. Distributions: Compare categories (bar charts, histograms, box plots)
3. Relationships: Show correlations (scatter plots, bubble charts)
4. Rankings: Top contributors/papers (horizontal bar charts, tables)
5. Networks: Collaboration or citation patterns (if applicable)
6. Heatmaps: Multi-dimensional patterns (conference × year, etc.)

Each visualization should:
- Answer a specific question about the story topic
- Use appropriate chart type for the data and insight
- Build on previous visualizations to deepen understanding
- Be implementable with Plotly in Python
- Use actual column names from the dataset (case-sensitive)

Important notes about the data:
- Years range from 1990 to 2024
- Conference values: 'SciVis', 'InfoVis', 'VAST', 'Vis'
- PaperType values: 'C' (conference), 'J' (journal), 'M' (misc)
- Many columns may have NaN values - plan accordingly
- Citation counts come from two sources: CitationCount_CrossRef and AminerCitationCount

Dataset description in JSON format:
{dataset_description_serialized}"""

    model = get_llm(node_name="visualization_idea_generation", temperature=0)
    visualizations_ideas_container = model.with_structured_output(VisualizationsIdeasContainer).invoke([SystemMessage(content=prompt)])
    assert isinstance(visualizations_ideas_container, VisualizationsIdeasContainer)
    return visualizations_ideas_container.visualizations_ideas
