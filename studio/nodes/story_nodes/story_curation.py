from models import StoryIdea, Visualization, StoryPart, Story


def story_curation_node(story_idea: StoryIdea, visualizations: list[Visualization]) -> Story:
    print("story_curation_node")
    story_parts = [
        StoryPart(
            intro_text="Some intro text",  # FIXME
            visualization=visualization,
        )
        for visualization in visualizations
    ]
    return Story(
        title=story_idea.title,
        parts=story_parts,
        conclusion="Some conclusion",  # FIXME
    )