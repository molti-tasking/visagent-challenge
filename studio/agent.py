from multiprocessing import Process, Queue
from typing import List
from pydantic import BaseModel
from langchain_core.messages import SystemMessage

from models import StoryIdea, VisualizationIdea, Visualization, VisualizationError, Story
from nodes.story_idea_generation import story_idea_generation_node
from nodes.story_nodes.visualization_idea_generation import visualization_idea_generation_node
from nodes.story_nodes.visualization_nodes.chart_code_generation import chart_code_generation_node
from nodes.story_nodes.visualization_nodes.visualization_generation import visualization_generation_node
from nodes.story_nodes.story_curation import story_curation_node
from nodes.report_creation import report_creation_node
from helpers import get_llm

# Import metrics tracking if available
try:
    from metrics.collector import MetricsCollector
    METRICS_ENABLED = True
except ImportError:
    METRICS_ENABLED = False


class StoryEvaluation(BaseModel):
    story_index: int
    quality_score: float
    relevance_score: float
    insight_score: float
    reasoning: str


class ReportCuration(BaseModel):
    evaluations: List[StoryEvaluation]
    selected_indices: List[int]
    ordering_rationale: str


# Generate visualization
def visualization_worker(visualization_idea: VisualizationIdea, visualization_q) -> None:
    MAX_RETRIES = 3
    visualization_or_visualization_error = None
    
    for attempt in range(MAX_RETRIES):
        try:
            chart_code = chart_code_generation_node(visualization_idea)
            result = visualization_generation_node(
                visualization_idea=visualization_idea,
                chart_code=chart_code,
            )
            
            if isinstance(result, Visualization):
                # Success - put the visualization and exit
                visualization_q.put(result)
                return
            elif isinstance(result, VisualizationError) and attempt < MAX_RETRIES - 1:
                # Error - log and retry with refined approach
                print(f"Visualization generation attempt {attempt + 1} failed: {result.error_message}")
                # Continue to next iteration for retry
                continue
            else:
                # Final attempt failed
                visualization_or_visualization_error = result
        except Exception as e:
            print(f"Unexpected error in visualization generation attempt {attempt + 1}: {str(e)}")
            if attempt == MAX_RETRIES - 1:
                visualization_or_visualization_error = VisualizationError(
                    error_type="UnexpectedError",
                    error_message=str(e),
                    traceback=""
                )
    
    # If all retries failed, put the error
    visualization_q.put(visualization_or_visualization_error)


# Generate story
def story_worker(story_idea: StoryIdea, story_q) -> None:
    # "Do More Citations Come from More References?"
    NUM_VISUALIZATIONS_IDEAS = 3
    visualizations_ideas = visualization_idea_generation_node(
        story_idea=story_idea,
        num_visualizations_ideas=NUM_VISUALIZATIONS_IDEAS,
    )

    # For each visualization idea: parallelize generation of visualizations
    visualization_q = Queue()  # stores returned values from each visualization_worker

    visualization_processes = [
        Process(target=visualization_worker, args=(visualization_idea, visualization_q))
        for visualization_idea in visualizations_ideas
    ]

    for p in visualization_processes:
        p.start()

    visualizations_or_visualization_errors: list[Visualization | VisualizationError] = []
    for _ in range(NUM_VISUALIZATIONS_IDEAS):
        visualizations_or_visualization_errors.append(visualization_q.get()) # pops stories from visualization_q using .get()

    for p in visualization_processes:
        p.join()

    visualizations = [  
        visualization_or_visualization_error
        for visualization_or_visualization_error in visualizations_or_visualization_errors
        if isinstance(visualization_or_visualization_error, Visualization)
    ]

    # Curate finalized story section using visualizations
    story = story_curation_node(
        story_idea=story_idea,
        visualizations=visualizations,
    )

    # Return story
    story_q.put(story)


def curate_report(stories: List[Story]) -> List[Story]:
    """
    Select and order the best stories for the final report using LLM evaluation.
    """
    if len(stories) <= 1:
        return stories
    
    # Create story summaries for evaluation
    story_summaries = []
    for i, story in enumerate(stories):
        num_visualizations = len(story.parts)
        summary = f"Story {i+1}: {story.title}\n"
        summary += f"  - Number of visualizations: {num_visualizations}\n"
        summary += f"  - Conclusion preview: {story.conclusion[:200]}..." if len(story.conclusion) > 200 else f"  - Conclusion: {story.conclusion}"
        story_summaries.append(summary)
    
    prompt = f"""You are a data report curator evaluating stories for a visualization report about the IEEE VIS Publications Dataset.
Your task is to evaluate each story and select the best ones for the final report.

Available Stories:
{chr(10).join(story_summaries)}

For each story, evaluate:
1. Quality Score (0-10): How well-structured and coherent is the story?
2. Relevance Score (0-10): How relevant is it to understanding VIS publication trends?
3. Insight Score (0-10): How insightful and valuable are the findings?

Then:
1. Select the top 2-3 stories that provide the best overall value
2. Order them in a logical sequence that builds understanding progressively
3. Provide a brief rationale for your ordering

Output your evaluation in JSON format."""

    curation = get_llm(node_name="report_curation", temperature=0, max_tokens=1000).with_structured_output(ReportCuration).invoke([
        SystemMessage(content=prompt)
    ])
    
    # Select and order stories based on curation
    selected_stories = [stories[i] for i in curation.selected_indices if i < len(stories)]
    
    # If no stories were selected or there was an error, return all stories
    if not selected_stories:
        return stories[:3]  # Return top 3 stories as fallback
    
    return selected_stories


# Generate report
def main() -> None:
    NUM_STORIES_IDEAS = 3

    stories_ideas = story_idea_generation_node(num_stories_ideas=NUM_STORIES_IDEAS)

    # For each story idea: parallelize generation of stories
    story_q = Queue()  # stores returned values from each story_worker

    story_processes = [
        Process(target=story_worker, args=(story_idea, story_q))
        for story_idea in stories_ideas
    ]

    for p in story_processes:
        p.start()

    stories = [  # pops stories from story_q using .get()
        story_q.get()
        for _ in range(NUM_STORIES_IDEAS)
    ]

    for p in story_processes:
        p.join()

    # Track metrics for story generation
    if METRICS_ENABLED:
        collector = MetricsCollector()
        collector.track_global("stories_generated", len(stories))
    
    # Curate report by selecting and ordering the best stories
    winning_stories = curate_report(stories)
    report_creation_node(winning_stories)


class Agent:
    def initialize(self) -> None:
        pass

    def process(self) -> None:
        main()
