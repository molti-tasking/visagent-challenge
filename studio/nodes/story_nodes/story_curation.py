from models import StoryIdea, Visualization, StoryPart, Story, ConciseStoryNarrative
from helpers import get_concise_llm
from validators import ConcisenessValidator
from utils import get_dataset_file_path
from utils.dataset_profiler import auto_profile_dataset
from utils.generic_prompts import story_curation_prompt


def story_curation_node(story_idea: StoryIdea, visualizations: list[tuple[Visualization, str]]) -> Story:

    # Return empty story if no valid visualizations
    if not visualizations:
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
    visualization_titles = [v[0].title for v in visualizations]
    
    # Extract visualization analyses for the generic prompt
    visualization_analyses = [v[1] for v in visualizations]

    # Generate prompts using generic prompt templates based on dataset profile
    system_message, user_message = story_curation_prompt(
        story_idea.title, 
        visualization_titles,
        visualization_analyses
    )

    # Get narrative using concise LLM configuration
    try:
        narrative: ConciseStoryNarrative = get_concise_llm(
            node_name="story_curation", 
            text_type="narrative", 
            max_words=1000
        ).with_structured_output(ConciseStoryNarrative).invoke([
            system_message, user_message
        ])
        
    except Exception as e:
        print(f"Error with concise narrative generation: {e}")
        # Fallback to basic narrative structure
        narrative: ConciseStoryNarrative = type("obj", (object,), {
            "visualization_narratives": [
                type("obj", (object,), {
                    "visualization_narrative": f"Chart {i+1} shows {v[0].title.lower()}."
                })() for i, v in enumerate(visualizations)
            ],
            "conclusion": "These findings provide valuable insights."
        })()
    
    # Create story parts with generated narrative
    story_parts = []
    for i, visualization in enumerate(visualizations):
        story_parts.append(
            StoryPart(
                intro_text=narrative.visualization_narratives[i].visualization_narrative,
                visualization=visualization[0],
            )
        )
    
    return Story(
        title=story_idea.title,
        parts=story_parts,
        conclusion=narrative.conclusion,
    )