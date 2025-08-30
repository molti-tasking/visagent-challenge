from multiprocessing import Process, Queue
from typing import List, Dict, Any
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
from utils import get_dataset_file_path
from utils.dataset_profiler import auto_profile_dataset, get_processing_config, sync_dataset_description
from utils.generic_prompts import chart_analysis_generation_prompt # MOVE (SEE TODO BELOW)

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


def collect_worker_metrics() -> Dict[str, Any]:
    """Collect metrics from the worker process's MetricsCollector."""
    # Check if metrics are enabled
    try:
        from metrics.collector import MetricsCollector
        metrics_enabled = True
    except ImportError:
        metrics_enabled = False
    
    if metrics_enabled:
        try:
            collector = MetricsCollector()
            # Get the metrics data from this worker's collector
            return {
                'llm_calls': len(collector.metrics.get('llm', [])),
                'llm_details': collector.metrics.get('llm', []),
                'visualization_count': len(collector.metrics.get('visualization', [])),
                'worker_metrics': collector.metrics.get('global', {})
            }
        except Exception as e:
            print(f"Error collecting worker metrics: {e}")
    return {'llm_calls': 0, 'llm_details': [], 'visualization_count': 0, 'worker_metrics': {}}

def generate_analysis_from_visualization(visualization: Visualization) -> str:
    """Generate insightful analysis text based on the visualization content."""
    # TODO: MOVE OUT TO A DEDICATED NODE, ADD DATA POINTS THRESHOLD AND IMPLEMENT HEURISTICS FOR ANALYSIS, ADD TRY CATCH, METRICS TRACKING, ETC.
    system_message, user_message = chart_analysis_generation_prompt(
        visualization.title, 
        visualization.caption, 
        visualization.figure
    )

    # Use concise LLM configuration optimized for analysis generation
    model = get_concise_llm(
        node_name="chart_analysis_generation", 
        text_type="analysis",  # Moderate token limit and temperature for analysis
        max_words=150  # Allow sufficient words for meaningful analysis
    )

    return model.invoke([system_message, user_message]).content
        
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
                # Success - collect metrics and put result with metrics
                worker_metrics = collect_worker_metrics()

                # GENERATE INSIGHTFUL ANALYSIS USING VISUALIZATION
                visualization_analysis = generate_analysis_from_visualization(result)
                visualization_q.put((result, visualization_analysis, worker_metrics))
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
    
    # If all retries failed, collect metrics and put the error with metrics
    worker_metrics = collect_worker_metrics()
    visualization_q.put((visualization_or_visualization_error, worker_metrics))


# Generate story
def story_worker(story_idea: StoryIdea, story_q) -> None:
    # Dynamic number of visualizations based on story complexity and dataset characteristics
    # For now using a fixed number, but this could be made dynamic based on story content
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

    visualizations_or_visualization_errors: list[tuple[Visualization, str, dict[str, Any]] | tuple[VisualizationError, dict[str, Any]]] = []
    aggregated_viz_metrics = {'llm_calls': 0, 'llm_details': []}
    
    for _ in range(NUM_VISUALIZATIONS_IDEAS):
        result_with_analysis_and_metrics = visualization_q.get()
        if isinstance(result_with_analysis_and_metrics[0], Visualization):
            result, visualization_analysis, metrics = result_with_analysis_and_metrics
            visualizations_or_visualization_errors.append((result, visualization_analysis))
            # Aggregate metrics from visualization workers
            aggregated_viz_metrics['llm_calls'] += metrics.get('llm_calls', 0)
            aggregated_viz_metrics['llm_details'].extend(metrics.get('llm_details', []))
        else:
            # VisualizationError
            visualizations_or_visualization_errors.append(result_with_analysis_and_metrics)

    for p in visualization_processes:
        p.join()

    visualizations = [  
        item
        for item in visualizations_or_visualization_errors
        if isinstance(item[0], Visualization)
    ]

    # Curate finalized story section using visualizations
    story = story_curation_node(
        story_idea=story_idea,
        visualizations=visualizations,
    )

    # Collect this story worker's metrics (including viz idea generation and story curation)
    story_worker_metrics = collect_worker_metrics()
    # Add the visualization worker metrics
    story_worker_metrics['llm_calls'] += aggregated_viz_metrics['llm_calls']
    story_worker_metrics['llm_details'].extend(aggregated_viz_metrics['llm_details'])
    
    # Return story with metrics
    story_q.put((story, story_worker_metrics))


def curate_report(stories: List[Story], target_story_count: int = 3) -> List[Story]:
    """
    Select and order the best stories for the final report using concise LLM evaluation.
    
    Args:
        stories: List of generated stories to curate
        target_story_count: Target number of stories for final report based on dataset complexity
    """
    if len(stories) <= 1:
        return stories
    
    # Create concise story summaries for evaluation
    story_summaries = []
    for i, story in enumerate(stories):
        num_viz = len(story.parts)
        conclusion_preview = story.conclusion[:1000] + "..." if len(story.conclusion) > 1000 else story.conclusion
        summary = f"{i+1}. {story.title} ({num_viz} viz) - {conclusion_preview}"
        story_summaries.append(summary)
    
    # System message: Role definition, behavioral constraints, output format rules
    system_message = SystemMessage(content=f"""You are a report curator for data visualization research.
Role: Select and order the most valuable stories efficiently.

Constraints:
- Evaluate quality, relevance, insight (0-10 scales)
- Brief rationale (under 20 words per story)
- Select exactly {target_story_count} stories for final report (MUST select this many)
- Ensure diverse analytical perspectives
- Prioritize complementary insights over just highest scores

Output: JSON with concise evaluations only.""")
    
    # User message: Specific task, input data, immediate instructions
    user_message = HumanMessage(content=f"""Stories:
{chr(10).join(story_summaries)}

Task: Evaluate and select best stories for final report.
Criteria: Maximize insight value while ensuring logical flow and diverse perspectives.

IMPORTANT: You MUST select exactly {target_story_count} stories (not fewer).

Provide:
1. Quality/Relevance/Insight scores (0-10) for each
2. Select indices of exactly {target_story_count} stories (REQUIRED)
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
        
        # Ensure we have exactly the target number of stories
        if len(selected_stories) < target_story_count:
            print(f"Warning: LLM selected {len(selected_stories)} stories, but target is {target_story_count}")
            # Add highest rated unselected stories to reach target
            unselected_indices = [i for i in range(len(stories)) if i not in curation.selected_indices]
            needed_count = target_story_count - len(selected_stories)
            selected_stories.extend([stories[i] for i in unselected_indices[:needed_count]])
            print(f"Added {needed_count} additional stories to reach target of {target_story_count}")
        elif len(selected_stories) > target_story_count:
            print(f"Warning: LLM selected {len(selected_stories)} stories, trimming to target of {target_story_count}")
            selected_stories = selected_stories[:target_story_count]
        
        # If no stories were selected or there was an error, return target number of stories
        if not selected_stories:
            print(f"No stories selected by curation, using fallback of {target_story_count} stories")
            return stories[:target_story_count]  # Return target number as fallback
        
        return selected_stories
        
    except Exception as e:
        print(f"Error in concise report curation: {e}")
        # Fallback to simple selection based on target count
        return stories[:target_story_count]


# Generate report
def main() -> None:
    # Profile the dataset to understand characteristics and determine processing configuration
    dataset_path = get_dataset_file_path()
    
    # Sync dataset documentation before profiling
    print("Synchronizing dataset documentation...")
    sync_dataset_description(dataset_path, force_update=False)
    
    try:
        print(f"Profiling dataset: {dataset_path}")
        profile = auto_profile_dataset(dataset_path)
        processing_config = get_processing_config(profile)
        
        print(f"Dataset Profile:")
        print(f"  Name: {profile.name}")
        print(f"  Size: {profile.rows:,} rows x {profile.columns} columns")
        print(f"  Complexity: {profile.processing_complexity}")
        print(f"  Column Types: {len(profile.numeric_columns)} numeric, {len(profile.categorical_columns)} categorical, {len(profile.datetime_columns)} datetime")
        
        print(f"Processing Configuration:")
        print(f"  Stories: {processing_config.num_stories}")
        print(f"  Temperature: {processing_config.llm_temperature}")
        print(f"  Max Tokens: {processing_config.max_tokens}")
        print(f"  Sampling Rate: {processing_config.sampling_rate}")
        
    except Exception as e:
        print(f"Error profiling dataset: {e}")
        print("Using default configuration")
        # Fallback to default configuration
        processing_config = type('DefaultConfig', (), {
            'num_stories': 3,
            'llm_temperature': 0.2,
            'max_tokens': 1200,
            'sampling_rate': 1.0
        })()
    
    # Use dynamic story count based on dataset characteristics
    NUM_STORIES_IDEAS = processing_config.num_stories
    print(f"\nGenerating {NUM_STORIES_IDEAS} story ideas based on dataset complexity...")

    stories_ideas = story_idea_generation_node(num_stories_ideas=NUM_STORIES_IDEAS)
    
    print(f"Generated {len(stories_ideas)} story ideas:")
    for i, idea in enumerate(stories_ideas):
        print(f"  {i+1}. {idea.title}")

    # For each story idea: parallelize generation of stories
    story_q = Queue()  # stores returned values from each story_worker

    story_processes = [
        Process(target=story_worker, args=(story_idea, story_q))
        for story_idea in stories_ideas
    ]
    
    print(f"Starting {len(story_processes)} story worker processes...")

    for p in story_processes:
        p.start()

    stories = []
    total_worker_llm_calls = 0
    all_worker_llm_details = []
    
    print(f"Collecting {NUM_STORIES_IDEAS} completed stories...")
    for i in range(NUM_STORIES_IDEAS):
        print(f"  Waiting for story {i+1}...")
        result = story_q.get()
        if isinstance(result, tuple):
            story, metrics = result
            stories.append(story)
            print(f"  ✅ Received story: {story.title}")
            # Aggregate metrics from story workers
            total_worker_llm_calls += metrics.get('llm_calls', 0)
            all_worker_llm_details.extend(metrics.get('llm_details', []))
        else:
            # Fallback for old format
            stories.append(result)
            print(f"  ✅ Received story (old format): {result.title}")

    for p in story_processes:
        p.join()

    # Track metrics for story generation
    if METRICS_ENABLED:
        collector = MetricsCollector()
        # Ensure we track the correct number of stories generated (should match NUM_STORIES_IDEAS)
        actual_stories_generated = max(len(stories), NUM_STORIES_IDEAS)
        collector.track_global("total_stories_generated", actual_stories_generated)
        collector.track_global("stories_in_pipeline", len(stories))  # For backwards compatibility
        
        # Track the aggregated worker LLM calls
        collector.track_global("worker_llm_calls", total_worker_llm_calls)
        
        # Add worker LLM details to the main collector
        for llm_detail in all_worker_llm_details:
            collector.metrics['llm'].append(llm_detail)
        
        # Calculate and track total LLM calls (main + workers)
        main_llm_calls = len([m for m in collector.metrics.get('llm', []) 
                             if m not in all_worker_llm_details])
        total_llm_calls = main_llm_calls + total_worker_llm_calls
        collector.track_global("total_llm_calls", total_llm_calls)
        collector.track_global("main_process_llm_calls", main_llm_calls)
    
    # Curate report by selecting and ordering the best stories based on dataset complexity
    target_story_count = min(processing_config.num_stories - 1, len(stories))  # Use most stories but allow some curation
    print(f"\nCurating final report from {len(stories)} generated stories...")
    print(f"Target stories for final report: {target_story_count} (based on dataset complexity)")
    winning_stories = curate_report(stories, target_story_count)
    print(f"Selected {len(winning_stories)} stories for final report:")
    for i, story in enumerate(winning_stories):
        print(f"  {i+1}. {story.title}")
    
    # Track final story count for accurate metrics
    if METRICS_ENABLED:
        collector = MetricsCollector()
        collector.track_global("stories_in_final_report", len(winning_stories))
    
    report_creation_node(winning_stories, original_story_count=len(stories))


class Agent:
    def initialize(self) -> None:
        pass

    def process(self) -> None:
        main()
