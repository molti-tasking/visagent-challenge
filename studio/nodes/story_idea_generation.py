from pydantic import BaseModel
from langchain_core.messages import SystemMessage, HumanMessage

from helpers import get_concise_llm
from models import StoryIdea
from validators import ConcisenessValidator


class StoriesIdeasContainer(BaseModel):
    stories_ideas: list[StoryIdea]


def story_idea_generation_node(num_stories_ideas: int) -> list[StoryIdea]:
    print("story_idea_generation_node")

    # System message: Role definition, behavioral constraints, output format rules
    system_message = SystemMessage(content="""You are a data analysis expert for IEEE VIS publications (1990-2024).
Role: Generate focused research questions about visualization publication trends.

Constraints:
- Each story title must be under 10 words
- Stories must be actionable through data analysis
- Focus on research trends, collaboration, impact, emerging topics

Output: JSON with concise, implementable story titles only.""")
    
    # User message: Specific task, input data, immediate instructions
    user_message = HumanMessage(content=f"""Dataset: IEEE VIS papers with citations, awards, authorship, conference data.

Task: Generate {num_stories_ideas} distinct story ideas.

Requirements:
- Reveal specific insights about visualization research community
- Ensure diverse analytical approaches
- Each story should have clear beginning, middle, conclusion potential

Examples of good story titles:
- "Citation Patterns Reveal Emerging Research Areas"
- "Cross-Conference Collaboration Trends Since 2000"
- "Award-Winning Papers: What Makes Them Special"

Generate {num_stories_ideas} similar focused, actionable story titles.""")

    try:
        # Use concise LLM configuration optimized for ideas
        stories_ideas_container = get_concise_llm(
            node_name="story_idea_generation", 
            text_type="ideas",
            max_words=100  # Conservative limit for all story titles combined
        ).with_structured_output(StoriesIdeasContainer).invoke([
            system_message, user_message
        ])
        
        # Validate story titles for conciseness
        validator = ConcisenessValidator()
        for i, story in enumerate(stories_ideas_container.stories_ideas):
            is_valid, message = validator.validate_text_length(
                story.title, f"story_idea_{i}", max_words=10
            )
            if not is_valid:
                print(f"WARNING: Story {i+1} title - {message}")
            
            # Score conciseness
            score = validator.score_conciseness(story.title, f"story_idea_{i}")
            print(f"Story {i+1} conciseness score: {score}/10")
        
    except Exception as e:
        print(f"Error with concise story generation: {e}")
        # Fallback to basic story ideas
        fallback_titles = [
            "VIS Citation Trends Over Time",
            "Conference Collaboration Patterns",
            "Impact of Award-Winning Papers"
        ]
        stories_ideas_container = StoriesIdeasContainer(
            stories_ideas=[StoryIdea(title=title) for title in fallback_titles[:num_stories_ideas]]
        )
    
    assert isinstance(stories_ideas_container, StoriesIdeasContainer)
    return stories_ideas_container.stories_ideas
