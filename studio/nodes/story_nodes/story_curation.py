from pydantic import BaseModel
from langchain_core.messages import SystemMessage
from typing import List

from models import StoryIdea, Visualization, StoryPart, Story
from helpers import get_llm


class VisualizationNarrative(BaseModel):
    intro_text: str
    insights: str


class StoryNarrative(BaseModel):
    introduction: str
    visualization_narratives: List[VisualizationNarrative]
    conclusion: str


def story_curation_node(story_idea: StoryIdea, visualizations: list[Visualization]) -> Story:
    print("story_curation_node")

    # Filter out any failed visualizations (this should be empty with the bug fix)
    valid_visualizations = [v for v in visualizations if v is not None]
    
    if not valid_visualizations:
        # Return empty story if no valid visualizations
        return Story(
            title=story_idea.title,
            parts=[],
            conclusion="No visualizations were successfully generated for this story."
        )
    
    # Generate narrative using LLM
    viz_descriptions = "\n".join([
        f"Visualization {i+1}: {v.title}\n- Figure caption: {v.caption}"
        for i, v in enumerate(valid_visualizations)
    ])
    
    prompt = f"""You are a data storytelling expert creating a narrative for a data analysis report.
You are given a story topic and a set of visualizations that explore this topic.
Your task is to create engaging narrative text that connects these visualizations into a coherent story.

Story Topic: {story_idea.title}

Available Visualizations:
{viz_descriptions}

Create narrative text with the following structure:
1. An introduction that sets up the story and explains what we'll explore (2-3 sentences)
2. For each visualization, provide:
   - intro_text: A lead-in paragraph that introduces what the visualization shows and why it's important (2-3 sentences)
   - insights: Key insights or patterns revealed by this visualization (2-3 sentences)
3. A conclusion that summarizes the key findings and their implications (3-4 sentences)

Focus on:
- Making connections between visualizations
- Highlighting interesting patterns and trends
- Explaining the significance of findings
- Using clear, engaging language
- Being specific and data-driven

Output the narrative in JSON format."""

    # Get narrative from LLM
    narrative = get_llm(node_name="story_curation", temperature=0.7, max_tokens=1500).with_structured_output(StoryNarrative).invoke([
        SystemMessage(content=prompt)
    ])
    
    # Create story parts with generated narrative
    story_parts = []
    for i, visualization in enumerate(valid_visualizations):
        if i < len(narrative.visualization_narratives):
            viz_narrative = narrative.visualization_narratives[i]
            intro_text = f"{viz_narrative.intro_text} {viz_narrative.insights}"
        else:
            # Fallback if we don't have enough narratives
            intro_text = f"This visualization explores {visualization.title}, providing additional insights into {story_idea.title}."
        
        story_parts.append(
            StoryPart(
                intro_text=intro_text,
                visualization=visualization,
            )
        )
    
    return Story(
        title=story_idea.title,
        parts=story_parts,
        conclusion=narrative.conclusion,
    )