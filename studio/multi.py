# Proof of concept using parallelization

from multiprocessing import Process, Queue

def story_worker(x, story_q):
    visualization_q = Queue() # stores returned visualization plots

    # Chart Code Generation
    print(f"Working with {x}")
    args = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
    args.reverse()
    processes = [Process(target=visualization_worker, args=(x, visualization_q)) for arg in args]
    
    for p in processes:
        p.start()

    for p in processes:
        p.join()
    
    # Get results
    results = [visualization_q.get() for _ in args] # .get() pops from results
    story_q.put(results)

def visualization_worker(y, visualization_q):
    visualization_q.put(y*y)


if __name__ == "__main__":
    # Story Idea Generation

    # For each story idea: parallelize generation of stories
    story_q = Queue() # stores returned stories

    args = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
    processes = [Process(target=story_worker, args=(arg, story_q)) for arg in args]

    for p in processes:
        p.start()

    for p in processes:
        p.join()
    
    # Get results
    results = [story_q.get() for _ in args] # .get() pops from results
    print("Results:", results)

