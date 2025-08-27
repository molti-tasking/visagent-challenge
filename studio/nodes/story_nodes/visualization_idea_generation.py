from pydantic import BaseModel
from langchain_core.messages import SystemMessage, HumanMessage

from helpers import get_concise_llm
from models import VisualizationIdea, StoryIdea
from validators import ConcisenessValidator


class VisualizationsIdeasContainer(BaseModel):
    visualizations_ideas: list[VisualizationIdea]


def visualization_idea_generation_node(story_idea: StoryIdea, num_visualizations_ideas: int) -> list[VisualizationIdea]:

    # System message: Role definition, behavioral constraints, output format rules
    system_message = SystemMessage(content="""You are a data visualization expert for IEEE VIS publications analysis.
Role: Design complementary charts that tell a data story efficiently.

Constraints:
- Titles under 8 words
- Descriptions under 15 words
- Use standard chart types (line, bar, scatter, heatmap)
- Must be implementable with Plotly

Output: JSON with concise, implementable visualization specs only.""")
    
    # User message: Specific task, input data, immediate instructions
    user_message = HumanMessage(content=f"""Story: {story_idea.title}

Task: Design {num_visualizations_ideas} visualizations.

Data: IEEE VIS papers (1990-2024) with citations, conferences, authors.
Available: Year, Conference (SciVis/InfoVis/VAST/Vis), CitationCount_CrossRef, AuthorNames-Deduped

Goal: Maximum insight with minimum complexity.

Chart types to consider:
- Time series: trends over years
- Bar charts: category comparisons
- Scatter plots: relationships
- Heatmaps: multi-dimensional patterns

Each visualization should answer one specific question about the story topic.""")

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
            
            # Score conciseness
            title_score = validator.score_conciseness(viz.title, f"viz_idea_{i}_title")
            desc_score = validator.score_conciseness(viz.description, f"viz_idea_{i}_desc")
            print(f"Viz {i+1} conciseness scores: title {title_score}/10, description {desc_score}/10")
        
    except Exception as e:
        print(f"Error with concise visualization generation: {e}")
        # Fallback to basic visualization ideas
        fallback_ideas = [
            VisualizationIdea(
                title="Citation Trends Over Time",
                description="Line chart showing citation patterns by year",
                used_columns=["Year", "CitationCount_CrossRef"]
            ),
            VisualizationIdea(
                title="Conference Paper Counts",
                description="Bar chart comparing paper volumes by conference",
                used_columns=["Conference", "Year"]
            ),
            VisualizationIdea(
                title="Author Collaboration Patterns",
                description="Scatter plot of authorship vs citations",
                used_columns=["AuthorNames-Deduped", "CitationCount_CrossRef"]
            )
        ]
        visualizations_ideas_container = VisualizationsIdeasContainer(
            visualizations_ideas=fallback_ideas[:num_visualizations_ideas]
        )
    
    assert isinstance(visualizations_ideas_container, VisualizationsIdeasContainer)
    return visualizations_ideas_container.visualizations_ideas
