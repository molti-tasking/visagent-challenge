import time
import os
import importlib.util
import sys
from typing import Any

# Import metrics tracking if available
try:
    from metrics.collector import MetricsCollector
    from metrics.analyzers import calculate_dataset_metrics
    from metrics.reporters import generate_console_report, generate_json_report
    METRICS_ENABLED = True
except ImportError:
    METRICS_ENABLED = False


def load_agent(agent_path: str) -> Any:
    if not os.path.exists(agent_path):
        raise ValueError("agent.py not found in submission")

    spec = importlib.util.spec_from_file_location("agent", agent_path)
    if spec is None or spec.loader is None:
        raise ValueError("Could not load agent.py")

    module = importlib.util.module_from_spec(spec)
    sys.modules["agent"] = module
    spec.loader.exec_module(module)

    if not hasattr(module, "Agent"):
        raise ValueError("agent.py must define an Agent class")

    return module.Agent()


def evaluate_agent(agent: Any) -> None:
    # Initialize metrics collection if enabled
    if METRICS_ENABLED:
        collector = MetricsCollector()
        collector.reset()  # Clear any previous metrics
        
        # Calculate dataset metrics
        dataset_path = os.path.join(os.path.dirname(__file__), "dataset.csv")
        if os.path.exists(dataset_path):
            dataset_metrics = calculate_dataset_metrics(dataset_path)
            collector.track_global("dataset_rows", dataset_metrics['rows'])
            collector.track_global("dataset_columns", dataset_metrics['columns'])
            collector.track_global("dataset_size_bytes", dataset_metrics['size_bytes'])
            print(f"📊 Dataset: {dataset_metrics['rows']:,} rows × {dataset_metrics['columns']} columns ({dataset_metrics['size_mb']:.1f} MB)")
    
    start_time = time.time()
    
    # Run the agent
    try:
        agent.initialize()
        agent.process()
    except Exception as e:
        print(f"Error during agent execution: {e}")
        raise
    
    total_time = time.time() - start_time
    print(f"Time taken: {total_time} seconds")
    
    # Generate metrics report if enabled
    if METRICS_ENABLED:
        # Track runtime and generate reports
        collector.track_global("total_runtime_seconds", total_time)
        
        # Print console report
        print(generate_console_report())
        
        # Save JSON report
        generate_json_report("metrics_output.json", collector)
        
        # Print summary
        report = collector.get_report()
        global_metrics = report['global_metrics']
        print("\n📈 Quick Summary:")
        print(f"  • LLM Calls: {global_metrics['total_llm_completions']}")
        print(f"  • Tokens Used: {global_metrics['total_tokens_consumed']:,}")
        print(f"  • Stories Generated: {global_metrics['total_stories_generated']}")


def main():
    agent_path = "agent.py"
    agent = load_agent(agent_path)
    evaluate_agent(agent)


if __name__ == "__main__":
    main()
