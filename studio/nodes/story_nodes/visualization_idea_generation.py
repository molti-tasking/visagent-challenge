from pydantic import BaseModel

from helpers import get_concise_llm
from models import VisualizationIdea, StoryIdea
from validators import ConcisenessValidator
from utils import get_dataset_file_path
from utils.dataset_profiler import auto_profile_dataset
from utils.generic_prompts import visualization_ideas_prompt


class VisualizationsIdeasContainer(BaseModel):
    visualizations_ideas: list[VisualizationIdea]


def visualization_idea_generation_node(story_idea: StoryIdea, num_visualizations_ideas: int) -> list[VisualizationIdea]:
    
    # Profile the dataset to understand its characteristics
    dataset_path = get_dataset_file_path()
    try:
        profile = auto_profile_dataset(dataset_path)
        print(f"Profiling dataset for visualization ideas: {profile.name}")
    except Exception as e:
        print(f"Error profiling dataset: {e}")
        # Create minimal fallback profile
        profile = type('FallbackProfile', (), {
            'name': 'Dataset',
            'rows': 1000,
            'columns': 5,
            'numeric_columns': ['value'],
            'categorical_columns': ['category'],
            'datetime_columns': [],
            'text_columns': [],
            'processing_complexity': 'standard'
        })()
    
    # Generate prompts using generic prompt templates based on dataset profile
    system_message, user_message = visualization_ideas_prompt(profile, story_idea.title, num_visualizations_ideas)

    try:
        # Use concise LLM configuration optimized for ideas
        model = get_concise_llm(
            node_name="visualization_idea_generation", 
            text_type="ideas",
            max_words=150  # Conservative limit for all visualization descriptions
        )
        visualizations_ideas_container = model.with_structured_output(VisualizationsIdeasContainer).invoke([
            system_message, user_message
        ])
        
        # Validate visualization ideas for conciseness
        validator = ConcisenessValidator()
        for i, viz in enumerate(visualizations_ideas_container.visualizations_ideas):
            # Validate title length (8 words max)
            title_valid, title_msg = validator.validate_text_length(
                viz.title, f"viz_idea_{i}_title", max_words=8
            )
            if not title_valid:
                print(f"WARNING: Viz {i+1} title - {title_msg}")
            
            # Validate description length (15 words max)
            desc_valid, desc_msg = validator.validate_text_length(
                viz.description, f"viz_idea_{i}_desc", max_words=15
            )
            if not desc_valid:
                print(f"WARNING: Viz {i+1} description - {desc_msg}")
            
    except Exception as e:
        print(f"Error with concise visualization generation: {e}")
        # Fallback to basic visualization ideas based on dataset profile
        fallback_ideas = []
        
        # Create fallback ideas based on available column types
        if profile.datetime_columns and profile.numeric_columns:
            fallback_ideas.append(VisualizationIdea(
                title="Time Series Analysis",
                description="Trends over time in the data",
                used_columns=profile.datetime_columns[:1] + profile.numeric_columns[:1]
            ))
        
        if profile.categorical_columns and profile.numeric_columns:
            fallback_ideas.append(VisualizationIdea(
                title="Category Comparison",
                description="Bar chart comparing categories",
                used_columns=profile.categorical_columns[:1] + profile.numeric_columns[:1]
            ))
        
        if len(profile.numeric_columns) >= 2:
            fallback_ideas.append(VisualizationIdea(
                title="Data Relationships",
                description="Scatter plot showing correlations",
                used_columns=profile.numeric_columns[:2]
            ))
        
        # Default fallback if no suitable columns found
        if not fallback_ideas:
            available_columns = (profile.numeric_columns + profile.categorical_columns + 
                               profile.datetime_columns + profile.text_columns)[:2]
            fallback_ideas.append(VisualizationIdea(
                title="Data Distribution",
                description="Overview of data patterns",
                used_columns=available_columns
            ))
        
        visualizations_ideas_container = VisualizationsIdeasContainer(
            visualizations_ideas=fallback_ideas[:num_visualizations_ideas]
        )
    
    assert isinstance(visualizations_ideas_container, VisualizationsIdeasContainer)
    return visualizations_ideas_container.visualizations_ideas
