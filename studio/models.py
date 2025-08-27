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


# Enhanced models for concise text generation
class ConciseVisualizationNarrative(BaseModel):
    """Enhanced visualization narrative with length constraints."""
    intro_text: str = Field(..., max_length=150, description="Brief introduction (max 150 chars)")
    key_insight: str = Field(..., max_length=120, description="Key insight (max 120 chars)")
    
    @field_validator('intro_text', 'key_insight')
    @classmethod
    def validate_conciseness(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Text cannot be empty")
        
        word_count = len(v.split())
        if word_count > 25:
            raise ValueError(f"Text too verbose: {word_count} words (max 25)")
        return v.strip()


class ConciseStoryNarrative(BaseModel):
    """Enhanced story narrative with strict length constraints and conciseness scoring."""
    introduction: str = Field(..., max_length=200, description="Story introduction (max 200 chars)")
    visualization_narratives: List[ConciseVisualizationNarrative] = Field(
        ..., description="List of concise visualization narratives"
    )
    conclusion: str = Field(..., max_length=250, description="Story conclusion (max 250 chars)")
    conciseness_score: int = Field(
        default=7, ge=1, le=10, description="Self-rated conciseness score (1-10)"
    )
    
    @field_validator('introduction', 'conclusion')
    @classmethod
    def validate_main_text_conciseness(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Text cannot be empty")
        
        word_count = len(v.split())
        if word_count > 35:
            raise ValueError(f"Text too verbose: {word_count} words (max 35)")
        return v.strip()
    
    @field_validator('visualization_narratives')
    @classmethod
    def validate_narrative_count(cls, v: List[ConciseVisualizationNarrative]) -> List[ConciseVisualizationNarrative]:
        if not v:
            raise ValueError("At least one visualization narrative is required")
        return v
