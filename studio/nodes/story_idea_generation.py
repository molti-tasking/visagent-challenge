from pydantic import BaseModel

from helpers import get_concise_llm
from models import StoryIdea
from validators import ConcisenessValidator
from utils import get_dataset_file_path
from utils.dataset_profiler import auto_profile_dataset
from utils.generic_prompts import story_ideas_prompt


class StoriesIdeasContainer(BaseModel):
    stories_ideas: list[StoryIdea]


def story_idea_generation_node(num_stories_ideas: int) -> list[StoryIdea]:
    print("story_idea_generation_node")
    
    # Profile the dataset to understand its characteristics
    dataset_path = get_dataset_file_path()
    try:
        profile = auto_profile_dataset(dataset_path)
        print(f"Dataset profiled: {profile.name} - {profile.rows:,} rows, {profile.columns} columns")
    except Exception as e:
        print(f"Error profiling dataset: {e}")
        # Create minimal fallback profile
        profile = type('FallbackProfile', (), {
            'name': 'Dataset',
            'rows': 1000,
            'columns': 5,
            'numeric_columns': [],
            'categorical_columns': [],
            'datetime_columns': [],
            'text_columns': [],
            'processing_complexity': 'standard',
            'suggested_story_types': ['statistical_summary', 'data_exploration']
        })()
    
    # Generate prompts using generic prompt templates based on dataset profile
    system_message, user_message = story_ideas_prompt(profile, num_stories_ideas)
    
    try:
        # Use concise LLM configuration optimized for ideas
        stories_ideas_container = get_concise_llm(
            node_name="story_idea_generation", 
            text_type="ideas",
            max_words=100  # Conservative limit for all story titles combined
        ).with_structured_output(StoriesIdeasContainer).invoke([
            system_message, user_message
        ])

        print(f"Generated stories: {stories_ideas_container.stories_ideas}")
        
        # Validate story titles for conciseness
        validator = ConcisenessValidator()
        for i, story in enumerate(stories_ideas_container.stories_ideas):
            is_valid, message = validator.validate_text_length(
                story.title, f"story_idea_{i}", max_words=10
            )
            if not is_valid:
                print(f"WARNING: Story {i+1} title - {message}")
        
    except Exception as e:
        print(f"Error with concise story generation: {e}")
        # Fallback to basic story ideas based on dataset profile
        fallback_titles = [
            f"Data Trends in {profile.name}",
            f"Patterns and Relationships Analysis",
            f"Key Insights from {profile.name}"
        ]
        stories_ideas_container = StoriesIdeasContainer(
            stories_ideas=[StoryIdea(title=title) for title in fallback_titles[:num_stories_ideas]]
        )
    
    assert isinstance(stories_ideas_container, StoriesIdeasContainer)
    return stories_ideas_container.stories_ideas
