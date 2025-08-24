from multiprocessing import Process, Queue

from models import StoryIdea, VisualizationIdea, Visualization, VisualizationError
from nodes.story_idea_generation import story_idea_generation_node
from nodes.story_nodes.visualization_idea_generation import visualization_idea_generation_node
from nodes.story_nodes.visualization_nodes.chart_code_generation import chart_code_generation_node
from nodes.story_nodes.visualization_nodes.visualization_generation import visualization_generation_node
from nodes.story_nodes.story_curation import story_curation_node
from nodes.report_creation import report_creation_node


# Generate visualization
def visualization_worker(visualization_idea: VisualizationIdea, visualization_q) -> None:

    chart_code = chart_code_generation_node(visualization_idea)
    visualization_or_visualization_error = visualization_generation_node(
        visualization_idea=visualization_idea,
        chart_code=chart_code,
    )
    # TODO: visualization improvement cycle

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

    # TODO: curate report by using LLM to select top stories and order in most logical sequence
    winning_stories = []
    report_creation_node(winning_stories)


class Agent:
    def initialize(self) -> None:
        pass

    def process(self) -> None:
        main()
