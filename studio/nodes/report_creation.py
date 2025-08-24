from models import Story


def build_html(stories: list[Story]) -> str:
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


def get_output_html_file_path() -> str:
    return "output.html"


def report_creation_node(stories: list[Story]) -> None:
    print("report_creation_node")
    output_html = build_html(stories)
    output_html_file_path = get_output_html_file_path()
    with open(output_html_file_path, "w", encoding="utf-8") as f:
        f.write(output_html)
