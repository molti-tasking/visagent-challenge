from pydantic import BaseModel, ConfigDict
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
