"""
Auto-profiling functionality for generic datasets.
Automatically analyzes CSV files to understand structure, types, and patterns.
"""

import os
import pandas as pd
import numpy as np
import json
from pathlib import Path
from typing import List, Dict, Any, Optional
from pydantic import BaseModel


class DatasetProfile(BaseModel):
    """Profile of a dataset with automatically discovered characteristics."""
    name: str                           # Inferred from filename
    rows: int
    columns: int
    numeric_columns: List[str]
    categorical_columns: List[str]
    datetime_columns: List[str]
    text_columns: List[str]
    missing_data_summary: Dict[str, float]  # column -> % missing
    suggested_story_types: List[str]    # "trends", "comparisons", "correlations"
    processing_complexity: str          # "fast", "standard", "complex"
    sample_data: Dict[str, Any]         # First few rows for context
    
    class Config:
        arbitrary_types_allowed = True


class ProcessingConfig(BaseModel):
    """Dynamic processing configuration based on dataset profile."""
    num_stories: int                    # Based on dataset size
    llm_temperature: float              # Based on data complexity
    max_tokens: int                     # Based on dataset richness
    batch_size: int                     # For large datasets
    sampling_rate: float               # For very large datasets (0.1 = 10%)


def estimate_total_rows(csv_path: str) -> int:
    """Efficiently estimate total rows for large files without loading entire dataset."""
    try:
        with open(csv_path, 'r', encoding='utf-8') as f:
            # Count lines in first 10KB and extrapolate
            sample_size = 10000
            sample = f.read(sample_size)
            lines_in_sample = sample.count('\n')
            
            # Get total file size
            file_size = os.path.getsize(csv_path)
            
            # Extrapolate (subtract 1 for header)
            estimated_rows = int((lines_in_sample * file_size / sample_size)) - 1
            return max(estimated_rows, 0)
    except Exception:
        return 1000  # Fallback estimate


def infer_categorical_columns(df: pd.DataFrame, max_unique_ratio: float = 0.1) -> List[str]:
    """Identify categorical columns based on data patterns."""
    categorical_cols = []
    
    for col in df.columns:
        if df[col].dtype == 'object':
            # Check if it looks like categories (low unique ratio)
            unique_ratio = df[col].nunique() / len(df)
            if unique_ratio <= max_unique_ratio or df[col].nunique() <= 20:
                categorical_cols.append(col)
        elif df[col].dtype in ['int64', 'int32']:
            # Check if numeric column has few unique values (could be categorical)
            if df[col].nunique() <= 10:
                categorical_cols.append(col)
                
    return categorical_cols


def infer_datetime_columns(df: pd.DataFrame) -> List[str]:
    """Identify datetime columns based on patterns and content."""
    datetime_cols = []
    
    for col in df.columns:
        # Check column names for common datetime patterns
        col_lower = col.lower()
        if any(word in col_lower for word in ['date', 'time', 'year', 'month', 'day']):
            # Try to convert and see if it works
            try:
                pd.to_datetime(df[col].dropna().iloc[:100], errors='raise')
                datetime_cols.append(col)
                continue
            except:
                pass
        
        # Check if values look like dates
        if df[col].dtype == 'object':
            sample = df[col].dropna().iloc[:10].astype(str)
            date_like_count = 0
            for val in sample:
                try:
                    pd.to_datetime(val)
                    date_like_count += 1
                except:
                    pass
            
            if date_like_count >= len(sample) * 0.8:  # 80% look like dates
                datetime_cols.append(col)
    
    return datetime_cols


def infer_text_columns(df: pd.DataFrame) -> List[str]:
    """Identify text columns (long strings, descriptions, etc.)."""
    text_cols = []
    
    for col in df.columns:
        if df[col].dtype == 'object':
            # Check average string length
            non_null_values = df[col].dropna().astype(str)
            if len(non_null_values) > 0:
                avg_length = non_null_values.str.len().mean()
                # If average length > 50 characters, consider it text
                if avg_length > 50:
                    text_cols.append(col)
    
    return text_cols


def generate_story_suggestions(profile: DatasetProfile) -> List[str]:
    """Generate story type suggestions based on dataset characteristics."""
    suggestions = []
    
    if profile.datetime_columns:
        suggestions.extend(["trends", "time_series", "evolution"])
    
    if len(profile.categorical_columns) >= 2:
        suggestions.extend(["comparisons", "distributions", "segmentation"])
    
    if len(profile.numeric_columns) >= 2:
        suggestions.extend(["correlations", "patterns", "outliers"])
    
    if profile.text_columns:
        suggestions.extend(["content_analysis", "text_patterns"])
    
    # Default suggestions if nothing specific detected
    if not suggestions:
        suggestions = ["statistical_summary", "data_exploration"]
    
    return list(set(suggestions))  # Remove duplicates


def auto_profile_dataset(csv_path: str) -> DatasetProfile:
    """
    Automatically analyze CSV file and generate comprehensive profile.
    
    Args:
        csv_path: Path to CSV file to analyze
        
    Returns:
        DatasetProfile with discovered characteristics
    """
    if not os.path.exists(csv_path):
        raise FileNotFoundError(f"Dataset file not found: {csv_path}")
    
    # Infer dataset name from filename
    dataset_name = Path(csv_path).stem.replace('_', ' ').replace('-', ' ').title()
    
    # Load sample for analysis (full dataset for small files)
    try:
        # First check file size to decide loading strategy
        file_size_mb = os.path.getsize(csv_path) / (1024 * 1024)
        
        if file_size_mb > 100:  # Large file - sample first 5000 rows
            df_sample = pd.read_csv(csv_path, nrows=5000)
            total_rows = estimate_total_rows(csv_path)
        else:  # Small/medium file - load completely
            df_sample = pd.read_csv(csv_path)
            total_rows = len(df_sample)
            
    except Exception as e:
        # Try different encoding if UTF-8 fails
        try:
            df_sample = pd.read_csv(csv_path, encoding='latin-1', nrows=1000)
            total_rows = estimate_total_rows(csv_path)
        except Exception:
            raise Exception(f"Could not read CSV file {csv_path}: {e}")
    
    # Analyze column types
    numeric_columns = df_sample.select_dtypes(include=[np.number]).columns.tolist()
    categorical_columns = infer_categorical_columns(df_sample)
    datetime_columns = infer_datetime_columns(df_sample)
    text_columns = infer_text_columns(df_sample)
    
    # Calculate missing data summary
    missing_summary = {}
    for col in df_sample.columns:
        missing_pct = (df_sample[col].isnull().sum() / len(df_sample)) * 100
        if missing_pct > 0:
            missing_summary[col] = round(missing_pct, 1)
    
    # Generate sample data for context (first 3 rows)
    sample_data = {}
    for col in df_sample.columns:
        sample_values = df_sample[col].dropna().head(3).tolist()
        sample_data[col] = sample_values
    
    # Determine processing complexity and configuration
    if total_rows < 1000:
        complexity = "fast"
    elif total_rows < 100000:
        complexity = "standard" 
    else:
        complexity = "complex"
    
    # Create profile
    profile = DatasetProfile(
        name=dataset_name,
        rows=total_rows,
        columns=len(df_sample.columns),
        numeric_columns=numeric_columns,
        categorical_columns=categorical_columns,
        datetime_columns=datetime_columns,
        text_columns=text_columns,
        missing_data_summary=missing_summary,
        suggested_story_types=generate_story_suggestions(
            type('TempProfile', (), {
                'datetime_columns': datetime_columns,
                'categorical_columns': categorical_columns,
                'numeric_columns': numeric_columns,
                'text_columns': text_columns
            })()
        ),
        processing_complexity=complexity,
        sample_data=sample_data
    )
    
    return profile


def validate_dataset_description(csv_path: str, json_path: str) -> Dict[str, Any]:
    """
    Validate if dataset_description.json matches the actual CSV structure.
    
    Args:
        csv_path: Path to the CSV file
        json_path: Path to the dataset_description.json file
        
    Returns:
        Dict with validation results and recommendations
    """
    result = {
        'json_exists': False,
        'columns_match': False,
        'missing_columns': [],
        'extra_columns': [],
        'recommendation': 'create_new',
        'existing_description': None
    }
    
    # Check if JSON exists
    if not os.path.exists(json_path):
        result['recommendation'] = 'create_new'
        return result
    
    result['json_exists'] = True
    
    try:
        # Load existing JSON
        with open(json_path, 'r', encoding='utf-8') as f:
            json_data = json.load(f)
            result['existing_description'] = json_data
        
        # Get column names from JSON
        json_columns = {col['name'] for col in json_data.get('data_columns', [])}
        
        # Get column names from CSV
        df_sample = pd.read_csv(csv_path, nrows=10)  # Just read header
        csv_columns = set(df_sample.columns)
        
        # Compare columns
        result['missing_columns'] = list(csv_columns - json_columns)  # In CSV but not JSON
        result['extra_columns'] = list(json_columns - csv_columns)    # In JSON but not CSV
        result['columns_match'] = len(result['missing_columns']) == 0 and len(result['extra_columns']) == 0
        
        if result['columns_match']:
            result['recommendation'] = 'keep_existing'
        elif len(result['missing_columns']) > len(result['extra_columns']):
            # More columns in CSV than JSON - likely new dataset
            result['recommendation'] = 'create_new'
        else:
            # Some columns missing, might be worth updating
            result['recommendation'] = 'update_existing'
            
    except Exception as e:
        print(f"Error validating dataset description: {e}")
        result['recommendation'] = 'create_new'
    
    return result


def generate_dataset_description(profile: DatasetProfile, csv_path: str) -> Dict[str, Any]:
    """
    Generate a dataset description JSON based on the dataset profile.
    
    Args:
        profile: DatasetProfile from auto_profile_dataset
        csv_path: Path to the CSV file for sampling
        
    Returns:
        Dict representing the dataset description
    """
    # Load a sample of the data for analysis
    try:
        df_sample = pd.read_csv(csv_path, nrows=1000)
    except Exception:
        df_sample = pd.read_csv(csv_path, nrows=100)  # Fallback to smaller sample
    
    data_columns = []
    
    for col in df_sample.columns:
        col_info = {
            'name': col,
            'description': f'Column containing {col.lower().replace("_", " ")} data',
            'notes': ''
        }
        
        # Determine column type and add specific notes
        if col in profile.numeric_columns:
            col_info['description'] = f'Numeric data for {col.lower().replace("_", " ")}'
            col_info['notes'] = f'Numeric column with values ranging from {df_sample[col].min()} to {df_sample[col].max()}'
        elif col in profile.categorical_columns:
            unique_vals = df_sample[col].dropna().unique()[:5]  # First 5 unique values
            col_info['description'] = f'Categorical data for {col.lower().replace("_", " ")}'
            col_info['notes'] = f'Categorical column with values like: {", ".join(map(str, unique_vals))}'
        elif col in profile.datetime_columns:
            col_info['description'] = f'Date/time information for {col.lower().replace("_", " ")}'
            col_info['notes'] = 'Date/time column - contains temporal data'
        elif col in profile.text_columns:
            col_info['description'] = f'Text content for {col.lower().replace("_", " ")}'
            col_info['notes'] = 'Text column with longer string content'
        
        # Add missing data information if applicable
        if col in profile.missing_data_summary:
            missing_pct = profile.missing_data_summary[col]
            col_info['notes'] += f' (Contains {missing_pct}% missing values)'
        
        data_columns.append(col_info)
    
    return {
        'dataset_name': profile.name,
        'dataset_size': {
            'rows': profile.rows,
            'columns': profile.columns
        },
        'data_quality': {
            'complexity': profile.processing_complexity
        },
        'column_types': {
            'numeric': profile.numeric_columns,
            'categorical': profile.categorical_columns,
            'datetime': profile.datetime_columns,
            'text': profile.text_columns
        },
        'data_columns': data_columns,
        'missing_data_summary': profile.missing_data_summary,
        'suggested_story_types': profile.suggested_story_types,
        'generation_info': {
            'generated_automatically': True,
            'generation_method': 'dataset_profiler',
            'note': 'This description was generated automatically based on dataset analysis. Update manually for domain-specific context.'
        }
    }


def sync_dataset_description(csv_path: str, force_update: bool = False) -> Optional[Dict[str, Any]]:
    """
    Synchronize dataset_description.json with the actual CSV file.
    
    Args:
        csv_path: Path to the CSV file
        force_update: If True, always regenerate the description
        
    Returns:
        Updated dataset description dict, or None if keeping existing
    """
    json_path = os.path.join(os.path.dirname(csv_path), 'dataset_description.json')
    
    if not force_update:
        # Validate existing description
        validation = validate_dataset_description(csv_path, json_path)
        
        print(f"Dataset documentation validation:")
        print(f"  JSON exists: {validation['json_exists']}")
        print(f"  Columns match: {validation['columns_match']}")
        if validation['missing_columns']:
            print(f"  Missing in JSON: {validation['missing_columns']}")
        if validation['extra_columns']:
            print(f"  Extra in JSON: {validation['extra_columns']}")
        print(f"  Recommendation: {validation['recommendation']}")
        
        if validation['recommendation'] == 'keep_existing':
            print("✅ Existing dataset description is accurate - keeping as is")
            return None
    
    # Generate new description
    print("🔄 Generating new dataset description...")
    profile = auto_profile_dataset(csv_path)
    new_description = generate_dataset_description(profile, csv_path)
    
    # Save the new description
    try:
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(new_description, f, indent=2, ensure_ascii=False)
        print(f"✅ Updated dataset description saved to {json_path}")
        return new_description
    except Exception as e:
        print(f"❌ Error saving dataset description: {e}")
        return None


def get_processing_config(profile: DatasetProfile) -> ProcessingConfig:
    """
    Generate processing configuration based on dataset profile.
    
    Args:
        profile: DatasetProfile from auto_profile_dataset
        
    Returns:
        ProcessingConfig with appropriate settings
    """
    if profile.processing_complexity == "fast":
        return ProcessingConfig(
            num_stories=2,
            llm_temperature=0.3,
            max_tokens=800,
            batch_size=10,
            sampling_rate=1.0
        )
    elif profile.processing_complexity == "standard":
        return ProcessingConfig(
            num_stories=4,
            llm_temperature=0.2,
            max_tokens=1200,
            batch_size=20,
            sampling_rate=1.0
        )
    else:  # complex
        return ProcessingConfig(
            num_stories=8,
            llm_temperature=0.1,
            max_tokens=1500,
            batch_size=50,
            sampling_rate=0.3  # Sample 30% for very large datasets
        )