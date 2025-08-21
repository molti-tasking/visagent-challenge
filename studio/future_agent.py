from multiprocessing import Process, Queue

# Generate story
def story_worker(x, story_q):
    # Visualization Idea Generation
    # "Do More Citations Come from More References?"
    visualization_ideas = [["Title", "Explaining Text", "Data_Columns"]]

    # For each visualization idea: parallelize generation of visualizations
    visualization_q = Queue() # stores returned values from each visualization_worker

    visualization_processes = [Process(target=visualization_worker, args=(visualization_idea, visualization_q)) for visualization_idea in visualization_ideas]
    
    for p in visualization_processes:
        p.start()

    for p in visualization_processes:
        p.join()
    
    # Curate Story using generated visualizations
    visualization_generations = [visualization_q.get() for _ in range(len(visualization_ideas))] # pops stories from story_q using .get() <--- MAKE FIXED NUMBER: range(len(story_ideas))
    ## stuff
    final_story = None

    # Return finalized story
    story_q.put(final_story)

# Generate visualization
def visualization_worker(y, visualization_q):
    visualization_q.put(y*y)


if __name__ == "__main__":
    # Story Idea Generation
    story_ideas = [["Do More Citations Come from More References?"]] # some arbitrary story, make classes instead

    # For each story idea: parallelize generation of stories
    story_q = Queue() # stores returned values from each story_worker

    story_processes = [Process(target=story_worker, args=(story, story_q)) for story in story_ideas]

    for p in story_processes:
        p.start()

    for p in story_processes:
        p.join()

    # Curate Report using generated stories
    story_generations = [story_q.get() for _ in range(len(story_ideas))] # pops stories from story_q using .get() <--- MAKE FIXED NUMBER: range(len(story_ideas))
    
    print("Results:", story_generations)