from typing import Dict, List, Optional
from pydantic import BaseModel
from datetime import datetime
from enum import Enum


class MetricType(str, Enum):
    GLOBAL = "global"
    VISUALIZATION = "visualization"
    LLM = "llm"


class LLMMetrics(BaseModel):
    node_name: str
    model: str
    temperature: float
    max_tokens: int
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    duration_seconds: float
    timestamp: datetime


class VisualizationMetrics(BaseModel):
    visualization_id: str
    title: str
    used_columns: List[str]
    data_points_count: int  # DPCR - Data Point Consumption Rate
    visualization_type: str  # e.g., "scatter", "bar", "line"
    generation_duration_seconds: float
    success: bool
    error_type: Optional[str] = None
    timestamp: datetime


class GlobalMetrics(BaseModel):
    dataset_rows: int
    dataset_columns: int
    dataset_size_bytes: int
    total_runtime_seconds: float
    total_stories_generated: int
    total_llm_completions: int
    total_tokens_consumed: int
    timestamp: datetime


class PerformanceReport(BaseModel):
    global_metrics: GlobalMetrics
    llm_metrics: List[LLMMetrics]
    visualization_metrics: List[VisualizationMetrics]
    generation_timestamp: datetime
    agent_version: str = "1.0"