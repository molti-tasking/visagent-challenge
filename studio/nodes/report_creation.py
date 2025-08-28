from models import Story
from jinja2 import Environment, FileSystemLoader
import os
from datetime import datetime
from utils import get_dataset_file_path
from utils.dataset_profiler import auto_profile_dataset

# Import metrics tracking if available
try:
    from metrics.collector import MetricsCollector
    METRICS_ENABLED = True
except ImportError:
    METRICS_ENABLED = False


def setup_template_environment():
    """Setup Jinja2 template environment with proper configuration"""
    template_dir = os.path.join(os.path.dirname(__file__), '../templates')
    env = Environment(
        loader=FileSystemLoader(template_dir),
        autoescape=True,
        trim_blocks=True,
        lstrip_blocks=True
    )
    
    # Add custom filters
    env.filters['dateformat'] = lambda x: x.strftime('%B %d, %Y')
    env.filters['format_number'] = lambda x: f"{x:,}" if x else "0"
    return env


def create_fallback_html(stories: list[Story]) -> str:
    """Fallback HTML generation using original string concatenation method"""
    # Get dataset name for fallback HTML
    try:
        dataset_path = get_dataset_file_path()
        profile = auto_profile_dataset(dataset_path)
        dataset_name = profile.name
    except Exception:
        dataset_name = "Dataset"
    
    html_sections = [
        "<!DOCTYPE html>",
        "<html>",
        "<head>",
        "<meta charset='utf-8'/>",
        f"<title>{dataset_name} — Proposed Visualizations</title>",
        "<script src='https://cdn.plot.ly/plotly-latest.min.js'></script>",
        "<style>body{font-family:system-ui,-apple-system,Segoe UI,Roboto,Ubuntu,'Helvetica Neue',Arial,'Noto Sans',sans-serif;max-width:1200px;margin:32px auto;padding:0 16px;} h2{margin-top:40px;} .chart{margin:12px 0 24px;}</style>",
        "</head>",
        "<body>",
        f"<h1>{dataset_name} — Proposed Visualizations</h1>"
    ]
    for story in stories:
        html_sections.append(f"<h2>{story.title}</h2>")
        for story_part in story.parts:
            html_sections.append(f"<p>{story_part.intro_text}</p>")
            html_sections.append("<div class='chart'>")
            html_sections.append(story_part.visualization.figure.to_html(full_html=False, include_plotlyjs=False, config={'displaylogo': False}))
            html_sections.append(f"Caption: {story_part.visualization.caption}")
            html_sections.append("</div>")
        html_sections.append(f"<p>{story.conclusion}</p>")
    html_sections.append("</body></html>")
    return "\n".join(html_sections)


def build_html(stories: list[Story], original_story_count: int = None) -> str:
    """Generate HTML report using Jinja2 templates with fallback to original method"""
    try:
        # Profile dataset to get its name and characteristics
        try:
            dataset_path = get_dataset_file_path()
            profile = auto_profile_dataset(dataset_path)
            dataset_name = profile.name
            print(f"Report generation using dataset: {dataset_name}")
        except Exception as e:
            print(f"Error profiling dataset for report: {e}")
            dataset_name = "Dataset"
        
        # Setup Jinja2 environment
        env = setup_template_environment()
        template = env.get_template('report.html')
        
        # Prepare template context
        context = {
            'title': f'{dataset_name} — Proposed Visualizations',
            'dataset_name': dataset_name,
            'stories': stories,
            'generated_at': datetime.now(),
            'total_visualizations': sum(len(story.parts) for story in stories) if stories else 0,
            'story_count': len(stories)
        }
        
        # Add comprehensive metrics if available
        if METRICS_ENABLED:
            collector = MetricsCollector()
            report = collector.get_report()
            global_metrics = report['global_metrics']
            llm_metrics = report['llm_metrics']
            
            # Calculate additional metrics for the report
            stories_in_report = len(stories)  # This is the actual final count
            
            # Use the passed original_story_count if available, otherwise fall back to global metrics
            if original_story_count is not None:
                stories_generated = original_story_count
            else:
                stories_generated = global_metrics.get('total_stories_generated', stories_in_report)
                # If the global_metrics value is 0, use stories_in_report as fallback
                if stories_generated == 0:
                    stories_generated = stories_in_report
            main_llm_calls = global_metrics.get('main_process_llm_calls', 0)
            worker_llm_calls = global_metrics.get('worker_llm_calls', 0)
            total_runtime = global_metrics.get('total_runtime_seconds', 0)
            total_tokens = global_metrics.get('total_tokens_consumed', 0)
            
            # Calculate efficiency metrics
            efficiency_metrics = {}
            if total_runtime > 0:
                efficiency_metrics['processing_rate'] = global_metrics.get('dataset_rows', 0) / total_runtime
                efficiency_metrics['tokens_per_second'] = total_tokens / total_runtime
            if stories_generated > 0:
                efficiency_metrics['tokens_per_story'] = total_tokens / stories_generated
                efficiency_metrics['avg_time_per_story'] = total_runtime / stories_generated

            # LLM node breakdown
            node_stats = {}
            if llm_metrics:
                for metric in llm_metrics:
                    node = metric['node_name']
                    if node not in node_stats:
                        node_stats[node] = {'count': 0, 'tokens': 0}
                    node_stats[node]['count'] += 1
                    node_stats[node]['tokens'] += metric['total_tokens']
            
            # Override the global_metrics with correct story count
            corrected_metrics = global_metrics.copy()
            corrected_metrics['total_stories_generated'] = stories_generated
            
            context['metrics'] = corrected_metrics
            context['efficiency_metrics'] = efficiency_metrics
            context['node_stats'] = node_stats
            context['stories_in_report'] = stories_in_report
            context['multiprocessing_stats'] = {
                'main_llm_calls': main_llm_calls,
                'worker_llm_calls': worker_llm_calls
            }
        
        # Render template
        return template.render(context)
        
    except Exception as e:
        # Log error but don't crash - use fallback method
        print(f"Template rendering error: {e}")
        print("Falling back to original HTML generation method...")
        return create_fallback_html(stories)


def get_output_html_file_path() -> str:
    return "output.html"


def report_creation_node(stories: list[Story], original_story_count: int = None) -> None:
    print("report_creation_node")
    output_html = build_html(stories, original_story_count)
    
    output_html_file_path = get_output_html_file_path()
    with open(output_html_file_path, "w", encoding="utf-8") as f:
        f.write(output_html)
