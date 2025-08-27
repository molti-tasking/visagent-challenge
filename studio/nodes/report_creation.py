from models import Story
from jinja2 import Environment, FileSystemLoader
import os
from datetime import datetime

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
    html_sections = [
        "<!DOCTYPE html>",
        "<html>",
        "<head>",
        "<meta charset='utf-8'/>",
        "<title>IEEE VIS Dataset — Proposed Visualizations</title>",
        "<script src='https://cdn.plot.ly/plotly-latest.min.js'></script>",
        "<style>body{font-family:system-ui,-apple-system,Segoe UI,Roboto,Ubuntu,'Helvetica Neue',Arial,'Noto Sans',sans-serif;max-width:1200px;margin:32px auto;padding:0 16px;} h2{margin-top:40px;} .chart{margin:12px 0 24px;}</style>",
        "</head>",
        "<body>",
        "<h1>IEEE VIS Dataset — Proposed Visualizations</h1>"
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


def build_html(stories: list[Story]) -> str:
    """Generate HTML report using Jinja2 templates with fallback to original method"""
    try:
        # Setup Jinja2 environment
        env = setup_template_environment()
        template = env.get_template('report.html')
        
        # Prepare template context
        context = {
            'title': 'IEEE VIS Dataset — Proposed Visualizations',
            'stories': stories,
            'generated_at': datetime.now(),
            'total_visualizations': sum(len(story.parts) for story in stories) if stories else 0
        }
        
        # Add metrics if available
        if METRICS_ENABLED:
            collector = MetricsCollector()
            report = collector.get_report()
            context['metrics'] = report['global_metrics']
        
        # Render template
        return template.render(context)
        
    except Exception as e:
        # Log error but don't crash - use fallback method
        print(f"Template rendering error: {e}")
        print("Falling back to original HTML generation method...")
        return create_fallback_html(stories)


def get_output_html_file_path() -> str:
    return "output.html"


def report_creation_node(stories: list[Story]) -> None:
    print("report_creation_node")
    output_html = build_html(stories)
    
    output_html_file_path = get_output_html_file_path()
    with open(output_html_file_path, "w", encoding="utf-8") as f:
        f.write(output_html)
