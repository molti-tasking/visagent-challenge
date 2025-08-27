import os
import sys
import inspect
import secrets
import time
import traceback
import importlib.util
from typing import Any, Callable, get_type_hints
import uuid

import pandas as pd
import plotly.graph_objects as go  # type: ignore

from models import VisualizationIdea, Visualization, VisualizationError
from utils import get_project_dir_path, load_chart_code_imports_serialized

# Import metrics tracking if available
try:
    from metrics.collector import MetricsCollector
    from metrics.analyzers import count_data_points, detect_visualization_type
    METRICS_ENABLED = True
except ImportError:
    METRICS_ENABLED = False


def get_sandbox_dir_path() -> str:
    return os.path.join(get_project_dir_path(), "sandbox")


def get_executable_file_name() -> str:
    random_suffix = secrets.token_hex(nbytes=8)
    return f"visualize_{random_suffix}.py"


def get_executable_file_path() -> str:
    sandbox_dir_path = get_sandbox_dir_path()
    executable_file_name = get_executable_file_name()
    return os.path.join(sandbox_dir_path, executable_file_name)


def get_dataset_file_path() -> str:
    return os.path.join(get_project_dir_path(), "dataset.csv")


def create_executable_file(executable_file_path: str, content: str) -> None:
    with open(executable_file_path, "w", encoding="utf-8") as f:
        f.write(content)


def load_function(
        executable_file_path: str,
        function_name: str,
        signature_checker_func: Callable[[Callable[..., Any]], bool],
        ) -> Callable[..., Any] | None:
    module_name = os.path.splitext(os.path.basename(executable_file_path))[0]  # use filename as module name
    spec = importlib.util.spec_from_file_location(module_name, executable_file_path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    function = getattr(module, function_name)
    if not inspect.isfunction(function) or not signature_checker_func(function):
        return None
    return function


def has_expected_signature_check(function: Callable[..., Any]) -> bool:
    sig = inspect.signature(function)
    params = list(sig.parameters.values())

    if len(params) != 1:
        return False

    p = params[0]
    hints = get_type_hints(function)
    if p.name != "df" or hints.get("df") is not pd.DataFrame:
        return False

    expected_return = tuple[str, go.Figure]
    if hints.get("return") != expected_return:
        return False

    return True


def load_vizualize_function(executable_file_path: str) -> Callable[[pd.DataFrame], tuple[str, go.Figure]] | None:
    return load_function(
        executable_file_path=executable_file_path,
        function_name="visualize",
        signature_checker_func=has_expected_signature_check,
    )


def load_dataset(dataset_file_path: str, used_columns: list[str]) -> pd.DataFrame:
    df = pd.read_csv(dataset_file_path)
    return df[used_columns].copy()


def visualization_generation_node(
        visualization_idea: VisualizationIdea,
        chart_code: str,
        ) -> Visualization | VisualizationError:
    
    # Start timing for metrics
    start_time = time.time()
    viz_id = str(uuid.uuid4())
    
    executable_file_path = get_executable_file_path()
    chart_code_imports_serialized = load_chart_code_imports_serialized()
    chart_code = chart_code_imports_serialized + "\n\n\n" + chart_code
    create_executable_file(
        executable_file_path=executable_file_path,
        content=chart_code,
    )
    
    # Track visualization attempt
    error_type = None
    title = ""
    figure = None
    
    try:
        visualize_function = load_vizualize_function(executable_file_path)
    except Exception as e:
        error_type = type(e).__name__
        duration = time.time() - start_time
        
        # Track failed visualization
        if METRICS_ENABLED:
            collector = MetricsCollector()
            collector.track_visualization(
                viz_id=viz_id,
                title="[Error: Function Load Failed]",
                used_columns=visualization_idea.used_columns,
                data_points_count=0,
                visualization_type="error",
                generation_duration=duration,
                success=False,
                error_type=error_type
            )
        
        return VisualizationError(
            error_type=error_type,
            error_message=str(e),
            traceback=traceback.format_exc(),
        )
    
    if visualize_function is None:
        error_type = "SignatureError"
        duration = time.time() - start_time
        
        # Track failed visualization
        if METRICS_ENABLED:
            collector = MetricsCollector()
            collector.track_visualization(
                viz_id=viz_id,
                title="[Error: Invalid Signature]",
                used_columns=visualization_idea.used_columns,
                data_points_count=0,
                visualization_type="error",
                generation_duration=duration,
                success=False,
                error_type=error_type
            )
        
        return VisualizationError(
            error_type="",
            error_message="Wrong function signature. The expected one was: def visualize(df: pd.DataFrame) -> tuple[str, go.Figure]",
            traceback="",
        )
    
    dataset_file_path = get_dataset_file_path()
    df = load_dataset(
        dataset_file_path=dataset_file_path,
        used_columns=visualization_idea.used_columns,
    )
    
    try:
        # Pass an explicit copy to avoid SettingWithCopyWarning in generated code
        title, figure = visualize_function(df.copy())
    except Exception as e:
        error_type = type(e).__name__
        duration = time.time() - start_time
        
        # Track failed visualization
        if METRICS_ENABLED:
            collector = MetricsCollector()
            collector.track_visualization(
                viz_id=viz_id,
                title="[Error: Execution Failed]",
                used_columns=visualization_idea.used_columns,
                data_points_count=0,
                visualization_type="error",
                generation_duration=duration,
                success=False,
                error_type=error_type
            )
        
        return VisualizationError(
            error_type=error_type,
            error_message=str(e),
            traceback=traceback.format_exc(),
        )
    
    # Track successful visualization
    duration = time.time() - start_time
    
    if METRICS_ENABLED and figure is not None:
        collector = MetricsCollector()
        data_points = count_data_points(figure)
        viz_type = detect_visualization_type(figure)
        
        collector.track_visualization(
            viz_id=viz_id,
            title=title,
            used_columns=visualization_idea.used_columns,
            data_points_count=data_points,
            visualization_type=viz_type,
            generation_duration=duration,
            success=True,
            error_type=None
        )
    
    # Generate a more natural caption based on the visualization idea
    columns_text = ', '.join(visualization_idea.used_columns)
    if len(visualization_idea.used_columns) == 1:
        columns_detail = f"analyzing the {columns_text} column"
    else:
        columns_detail = f"using data from {columns_text} columns"
    
    caption = f"{visualization_idea.description} The chart is generated by {columns_detail} from the IEEE VIS Publications Dataset."
    
    return Visualization(
        title=title,
        figure=figure,
        caption=caption,
    )
