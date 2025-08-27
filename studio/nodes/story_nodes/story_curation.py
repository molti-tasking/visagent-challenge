from langchain_core.messages import SystemMessage, HumanMessage

from models import StoryIdea, Visualization, StoryPart, Story, ConciseStoryNarrative
from helpers import get_concise_llm
from validators import ConcisenessValidator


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
    
    # Create concise visualization descriptions
    viz_descriptions = "\n".join([
        f"{i+1}. {v.title}"
        for i, v in enumerate(valid_visualizations)
    ])
    
    # System message: Role definition, behavioral constraints, output format rules
    system_message = SystemMessage(content="""You are a concise data storytelling expert for IEEE VIS research.
Role: Create brief, impactful narratives connecting visualizations.

Constraints:
- Maximum 25 words per visualization insight
- Maximum 35 words per introduction/conclusion
- Focus only on key patterns and trends
- Use precise, data-driven language
- Self-rate conciseness (7-10 expected)

Output: JSON with length-validated fields only.""")
    
    # User message: Specific task, input data, immediate instructions
    user_message = HumanMessage(content=f"""Story: {story_idea.title}

Visualizations:
{viz_descriptions}

Task: Generate concise narrative connecting these visualizations.
Requirements:
- Explain what each visualization reveals about the story topic
- Connect insights across visualizations
- Highlight the most significant findings
- Target total narrative under 200 words

Focus on quality over quantity - every word must add value.""")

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
        print(f"Story curation conciseness score: {narrative.conciseness_score}/10")
        for field, result in validation_results.items():
            if isinstance(result, dict) and not result.get('is_valid', True):
                print(f"WARNING: {field} - {result['message']}")
        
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