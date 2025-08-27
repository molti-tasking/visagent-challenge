from multiprocessing import Process, Queue
from typing import List
from pydantic import BaseModel, Field, field_validator
from langchain_core.messages import SystemMessage, HumanMessage

from models import StoryIdea, VisualizationIdea, Visualization, VisualizationError, Story
from nodes.story_idea_generation import story_idea_generation_node
from nodes.story_nodes.visualization_idea_generation import visualization_idea_generation_node
from nodes.story_nodes.visualization_nodes.chart_code_generation import chart_code_generation_node
from nodes.story_nodes.visualization_nodes.visualization_generation import visualization_generation_node
from nodes.story_nodes.story_curation import story_curation_node
from nodes.report_creation import report_creation_node
from helpers import get_concise_llm
from validators import ConcisenessValidator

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


# Enhanced models for concise report curation
class ConciseStoryEvaluation(BaseModel):
    """Concise story evaluation with length constraints."""
    story_index: int
    quality_score: float
    relevance_score: float  
    insight_score: float
    reasoning: str = Field(..., max_length=100, description="Brief rationale (max 100 chars)")
    
    @field_validator('reasoning')
    @classmethod
    def validate_reasoning_conciseness(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Reasoning cannot be empty")
        
        word_count = len(v.split())
        if word_count > 20:
            raise ValueError(f"Reasoning too verbose: {word_count} words (max 20)")
        return v.strip()


class ConciseReportCuration(BaseModel):
    """Enhanced report curation with concise rationale."""
    evaluations: List[ConciseStoryEvaluation]
    selected_indices: List[int]
    ordering_rationale: str = Field(..., max_length=150, description="Brief ordering rationale (max 150 chars)")
    
    @field_validator('ordering_rationale')
    @classmethod
    def validate_rationale_conciseness(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Ordering rationale cannot be empty")
        
        word_count = len(v.split())
        if word_count > 25:
            raise ValueError(f"Rationale too verbose: {word_count} words (max 25)")
        return v.strip()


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
    Select and order the best stories for the final report using concise LLM evaluation.
    """
    if len(stories) <= 1:
        return stories
    
    # Create concise story summaries for evaluation
    story_summaries = []
    for i, story in enumerate(stories):
        num_viz = len(story.parts)
        conclusion_preview = story.conclusion[:100] + "..." if len(story.conclusion) > 100 else story.conclusion
        summary = f"{i+1}. {story.title} ({num_viz} viz) - {conclusion_preview}"
        story_summaries.append(summary)
    
    # System message: Role definition, behavioral constraints, output format rules
    system_message = SystemMessage(content="""You are a report curator for data visualization research.
Role: Select and order the most valuable stories efficiently.

Constraints:
- Evaluate quality, relevance, insight (0-10 scales)
- Brief rationale (under 20 words per story)
- Select top 2-3 stories maximum

Output: JSON with concise evaluations only.""")
    
    # User message: Specific task, input data, immediate instructions
    user_message = HumanMessage(content=f"""Stories:
{chr(10).join(story_summaries)}

Task: Evaluate and select best stories for final report.
Criteria: Maximize insight value while ensuring logical flow.

Provide:
1. Quality/Relevance/Insight scores (0-10) for each
2. Select indices of top 2-3 stories
3. Brief ordering rationale (under 25 words)""")

    try:
        # Use concise LLM configuration optimized for evaluation
        curation = get_concise_llm(
            node_name="report_curation", 
            text_type="evaluation",
            max_words=100  # Conservative limit for all evaluation text
        ).with_structured_output(ConciseReportCuration).invoke([
            system_message, user_message
        ])
        
        # Validate the curation rationale
        validator = ConcisenessValidator()
        rationale_valid, rationale_msg = validator.validate_text_length(
            curation.ordering_rationale, "report_curation_rationale", max_words=25
        )
        if not rationale_valid:
            print(f"WARNING: Curation rationale - {rationale_msg}")
        
        # Validate individual evaluation reasoning
        for i, evaluation in enumerate(curation.evaluations):
            reasoning_valid, reasoning_msg = validator.validate_text_length(
                evaluation.reasoning, f"report_curation_reasoning_{i}", max_words=20
            )
            if not reasoning_valid:
                print(f"WARNING: Story {evaluation.story_index} reasoning - {reasoning_msg}")
        
        print(f"Report curation completed with {len(curation.selected_indices)} stories selected")
        
        # Select and order stories based on curation
        selected_stories = [stories[i] for i in curation.selected_indices if i < len(stories)]
        
        # If no stories were selected or there was an error, return all stories
        if not selected_stories:
            print("No stories selected by curation, using fallback")
            return stories[:3]  # Return top 3 stories as fallback
        
        return selected_stories
        
    except Exception as e:
        print(f"Error in concise report curation: {e}")
        # Fallback to simple selection
        return stories[:3]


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
