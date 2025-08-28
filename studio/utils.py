import os
import json
from typing import cast, Any
from pathlib import Path


def get_project_dir_path() -> Path:
    return Path(__file__).resolve().parent


def load_dataset_description_serialized(used_columns: list[str] | None, columns_only: bool) -> str:
    dataset_description_file_path = os.path.join(get_project_dir_path(), "dataset_description.json")
    with open(dataset_description_file_path, encoding="utf-8") as f:
        dataset_description = cast(dict[str, Any], json.load(f))
    if used_columns is not None:
        dataset_description["data_columns"] = [
            column
            for column in dataset_description["data_columns"]
            if column["name"] in used_columns
        ]
    if columns_only:
        dataset_description = {
            "data_columns": dataset_description["data_columns"],
        }
    return json.dumps(dataset_description, ensure_ascii=False, indent=4)


def get_dataset_file_path() -> str:
    """Get the path to the dataset CSV file. Change this to use a different dataset."""
    return os.path.join(get_project_dir_path(), "dataset.csv")


def load_chart_code_imports_serialized() -> str:
    chart_code_imports_file_path = os.path.join(get_project_dir_path(), "chart_code_imports.txt")
    with open(chart_code_imports_file_path, encoding="utf-8") as f:
        return f.read().strip()
