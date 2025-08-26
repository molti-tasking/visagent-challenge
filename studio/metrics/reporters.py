"""Reporters for generating metrics output in various formats."""

from .collector import MetricsCollector


def generate_console_report() -> str:
    """Generate a formatted console report of collected metrics.
        
    Returns:
        Formatted string for console output
    """
    collector = MetricsCollector()
    report = collector.get_report()
    global_metrics = report['global_metrics']
    llm_metrics = report['llm_metrics']
    
    lines = [
        "\n" + "=" * 80,
        "PERFORMANCE METRICS REPORT",
        "=" * 80,
        "\n📊 Dataset Processing:",
        f"  • Rows processed: {global_metrics['dataset_rows']:,}",
        f"  • Columns: {global_metrics['dataset_columns']}",
        f"  • Dataset size: {global_metrics['dataset_size_bytes'] / 1024:.1f} KB",
        "\n⏱️  Runtime Performance:",
        f"  • Total runtime: {global_metrics['total_runtime_seconds']:.2f} seconds",
        f"  • Stories generated: {global_metrics['total_stories_generated']}",
        "\n🤖 LLM Usage:",
        f"  • Total completions: {global_metrics['total_llm_completions']}",
        f"  • Total tokens consumed: {global_metrics['total_tokens_consumed']:,}",
    ]
    
    if llm_metrics:
        lines.append("\n  LLM Calls by Node:")
        node_stats = {}
        for metric in llm_metrics:
            node = metric['node_name']
            if node not in node_stats:
                node_stats[node] = {'count': 0, 'tokens': 0}
            node_stats[node]['count'] += 1
            node_stats[node]['tokens'] += metric['total_tokens']
        
        for node, stats in node_stats.items():
            lines.append(f"    • {node}: {stats['count']} calls, {stats['tokens']:,} tokens")
    
    lines.append("\n" + "=" * 80 + "\n")
    return "\n".join(lines)


def generate_json_report(filepath: str = 'metrics_output.json') -> None:
    """Generate a JSON report of collected metrics.
    
    Args:
        filepath: Path to save the JSON report
    """
    collector = MetricsCollector()
    collector.save_to_json(filepath)
    print(f"📊 Metrics saved to {filepath}")

