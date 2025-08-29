from pydantic import BaseModel, ConfigDict, Field, field_validator
from typing import List
import plotly.graph_objects as go  # type: ignore


class StoryIdea(BaseModel):
    title: str


class VisualizationIdea(BaseModel):
    title: str
    description: str
    used_columns: list[str]


class Visualization(BaseModel):
    title: str
    figure: go.Figure
    caption: str

    model_config = ConfigDict(arbitrary_types_allowed=True)


class VisualizationError(BaseModel):
    error_type: str
    error_message: str
    traceback: str


class StoryPart(BaseModel):
    intro_text: str
    visualization: Visualization


class Story(BaseModel):
    title: str
    parts: list[StoryPart]
    conclusion: str


# Story Narrative Curation with Conciseness Constraints
# intro_text --> visualization_narrative
class ConciseVisualizationNarrative(BaseModel):
    visualization_narrative: str = Field(..., description="Analysis of visualization")

class ConciseStoryNarrative(BaseModel):
    visualization_narratives: List[ConciseVisualizationNarrative] = Field(
        ..., description="List of visualization narratives"
    )
    conclusion: str = Field(..., description="Story conclusion (max 1000 chars)") # Key insights
    # conclusion: str = Field(..., max_length=1000, description="Story conclusion (max 1000 chars)") # Key insights