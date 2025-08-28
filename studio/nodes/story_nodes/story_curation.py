from models import StoryIdea, Visualization, StoryPart, Story, ConciseStoryNarrative
from helpers import get_concise_llm
from validators import ConcisenessValidator
from utils import get_dataset_file_path
from utils.dataset_profiler import auto_profile_dataset
from utils.generic_prompts import story_curation_prompt


def story_curation_node(story_idea: StoryIdea, visualizations: list[Visualization]) -> Story:

    # Filter out any failed visualizations (this should be empty with the bug fix)
    valid_visualizations = [v for v in visualizations if v is not None]
    
    if not valid_visualizations:
        # Return empty story if no valid visualizations
        return Story(
            title=story_idea.title,
            parts=[],
            conclusion="No visualizations were successfully generated for this story."
        )
    
    # Profile the dataset to understand its characteristics
    dataset_path = get_dataset_file_path()
    try:
        profile = auto_profile_dataset(dataset_path)
        print(f"Profiling dataset for story curation: {profile.name}")
    except Exception as e:
        print(f"Error profiling dataset: {e}")
        # Create minimal fallback profile
        profile = type('FallbackProfile', (), {
            'name': 'Dataset',
            'rows': 1000,
            'columns': 5,
        })()
    
    # Extract visualization titles for the generic prompt
    visualization_titles = [v.title for v in valid_visualizations]
    
    # Generate prompts using generic prompt templates based on dataset profile
    system_message, user_message = story_curation_prompt(
        profile, 
        story_idea.title, 
        visualization_titles
    )

    # Get narrative using concise LLM configuration
    try:
        narrative = get_concise_llm(
            node_name="story_curation", 
            text_type="narrative", 
            max_words=200
        ).with_structured_output(ConciseStoryNarrative).invoke([
            system_message, user_message
        ])
        
        # Validate the generated narrative
        validator = ConcisenessValidator()
        validation_results = validator.validate_structured_output(
            narrative.model_dump(), 
            "story_curation",
            {
                'introduction': 35,
                'conclusion': 35,
                'intro_text': 25,
                'key_insight': 20
            }
        )
        
        # Log validation results
        for field, result in validation_results.items():
            if isinstance(result, dict) and not result.get('is_valid', True):
                print(f"WARNING: {field} - {result['message']}")
            else:
                print(f"Valid field: {field}")

        
    except Exception as e:
        print(f"Error with concise narrative generation: {e}")
        # Fallback to basic narrative structure
        narrative = type('obj', (object,), {
            'introduction': f"Analysis of {story_idea.title} reveals key insights.",
            'visualization_narratives': [
                type('obj', (object,), {
                    'intro_text': f"Chart {i+1} shows {v.title.lower()}.",
                    'key_insight': "Key patterns emerge from the data."
                })() for i, v in enumerate(valid_visualizations)
            ],
            'conclusion': "These findings provide valuable insights."
        })()
    
    # Create story parts with generated narrative
    story_parts = []
    for i, visualization in enumerate(valid_visualizations):
        if hasattr(narrative, 'visualization_narratives') and i < len(narrative.visualization_narratives):
            viz_narrative = narrative.visualization_narratives[i]
            if hasattr(viz_narrative, 'intro_text') and hasattr(viz_narrative, 'key_insight'):
                intro_text = f"{viz_narrative.intro_text} {viz_narrative.key_insight}"
            else:
                intro_text = f"This visualization explores {visualization.title.lower()}, revealing insights about {story_idea.title.lower()}."
        else:
            # Fallback for missing narratives
            intro_text = f"This visualization shows {visualization.title.lower()} related to {story_idea.title.lower()}."
        
        story_parts.append(
            StoryPart(
                intro_text=intro_text,
                visualization=visualization,
            )
        )
    
    return Story(
        title=story_idea.title,
        parts=story_parts,
        conclusion=narrative.conclusion if hasattr(narrative, 'conclusion') else f"Analysis of {story_idea.title} provides valuable insights.",
    )