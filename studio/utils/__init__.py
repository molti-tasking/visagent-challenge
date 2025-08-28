"""
Utils package for generic dataset processing and analysis.
"""

# Import functions from the main utils module to avoid import conflicts
import os
import importlib.util

# Add parent directory to path and import the utils module directly
parent_dir = os.path.dirname(os.path.dirname(__file__))
utils_file_path = os.path.join(parent_dir, 'utils.py')

# Load the utils module directly
spec = importlib.util.spec_from_file_location("utils_module", utils_file_path)
utils_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(utils_module)

# Expose the functions
get_dataset_file_path = utils_module.get_dataset_file_path
get_project_dir_path = utils_module.get_project_dir_path
load_dataset_description_serialized = utils_module.load_dataset_description_serialized
load_chart_code_imports_serialized = utils_module.load_chart_code_imports_serialized

__all__ = [
    'get_dataset_file_path', 
    'get_project_dir_path', 
    'load_dataset_description_serialized', 
    'load_chart_code_imports_serialized'
]