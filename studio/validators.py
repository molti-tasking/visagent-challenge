"""
Conciseness validation utilities integrated with the existing metrics system.
"""

# Import metrics tracking if available
try:
    from metrics.collector import MetricsCollector
    METRICS_ENABLED = True
except ImportError:
    METRICS_ENABLED = False


class ConcisenessValidator:
    """
    Text conciseness validation and scoring system integrated with MetricsCollector.
    """
    
    def __init__(self, metrics_collector=None):
        """
        Initialize validator with optional metrics collector.
        
        Args:
            metrics_collector: MetricsCollector instance, or None to use singleton
        """
        # Integration with existing MetricsCollector
        self.collector = metrics_collector or (MetricsCollector() if METRICS_ENABLED else None)
    
    def validate_text_length(self, text: str, node_name: str, max_words: int = 50) -> tuple[bool, str]:
        """
        Validate text length against constraints with metrics tracking.
        
        Args:
            text: Text to validate
            node_name: Node name for metrics tracking
            max_words: Maximum allowed word count
            
        Returns:
            Tuple of (is_valid, message)
        """
        if not text:
            return True, "Empty text is acceptable"
            
        word_count = len(text.split())
        char_count = len(text)
        
        # Track metrics in existing collector system
        if self.collector:
            self.collector.track_global(f'{node_name}_text_word_count', word_count)
            self.collector.track_global(f'{node_name}_text_char_count', char_count)
            self.collector.track_global(f'{node_name}_text_meets_length_constraint', word_count <= max_words)
        
        if word_count > max_words:
            return False, f"Text too long: {word_count} words (max {max_words})"
        return True, "Length acceptable"
    
    def score_conciseness(self, text: str, node_name: str) -> float:
        """
        Score text conciseness from 0-10, integrated with metrics tracking.
        
        Args:
            text: Text to score
            node_name: Node name for metrics tracking
            
        Returns:
            Conciseness score (0-10, higher is more concise)
        """
        if not text.strip():
            return 0.0
        
        word_count = len(text.split())
        char_count = len(text)
        
        # Scoring algorithm based on word density and clarity
        avg_word_length = char_count / word_count if word_count > 0 else 0
        
        # Prefer concise, clear language (around 4-5 chars per word optimal)
        density_score = min(10, max(0, 10 - abs(avg_word_length - 4.5)))
        
        # Penalize excessive length with diminishing returns
        if word_count <= 30:
            length_score = 10  # Optimal range
        elif word_count <= 50:
            length_score = 10 - ((word_count - 30) * 0.2)  # Gradual penalty
        else:
            length_score = max(0, 6 - ((word_count - 50) * 0.1))  # Steeper penalty
        
        # Combined score
        conciseness_score = round((density_score + length_score) / 2, 1)
        
        # Track in existing metrics system
        if self.collector:
            self.collector.track_global(f'{node_name}_conciseness_score', conciseness_score)
            self.collector.track_global(f'{node_name}_avg_word_length', avg_word_length)
        
        return conciseness_score
    
    def validate_structured_output(self, structured_data: dict, node_name: str, field_constraints: dict = None) -> dict:
        """
        Validate structured output fields for conciseness.
        
        Args:
            structured_data: Dictionary with text fields to validate
            node_name: Node name for metrics tracking
            field_constraints: Dict mapping field names to max word counts
            
        Returns:
            Dict with validation results for each field
        """
        field_constraints = field_constraints or {}
        results = {}
        
        for field_name, value in structured_data.items():
            if isinstance(value, str) and value.strip():
                max_words = field_constraints.get(field_name, 50)
                is_valid, message = self.validate_text_length(
                    value, f"{node_name}_{field_name}", max_words
                )
                conciseness_score = self.score_conciseness(
                    value, f"{node_name}_{field_name}"
                )
                
                results[field_name] = {
                    'is_valid': is_valid,
                    'message': message,
                    'word_count': len(value.split()),
                    'conciseness_score': conciseness_score,
                    'max_words': max_words
                }
            elif isinstance(value, list):
                # Handle lists of text items (like visualization narratives)
                results[field_name] = []
                for i, item in enumerate(value):
                    if hasattr(item, '__dict__'):
                        # Handle nested objects
                        nested_results = self.validate_structured_output(
                            item.__dict__, f"{node_name}_{field_name}_{i}", field_constraints
                        )
                        results[field_name].append(nested_results)
                    elif isinstance(item, str):
                        max_words = field_constraints.get(f"{field_name}_item", 30)
                        is_valid, message = self.validate_text_length(
                            item, f"{node_name}_{field_name}_{i}", max_words
                        )
                        results[field_name].append({
                            'is_valid': is_valid,
                            'message': message,
                            'word_count': len(item.split())
                        })
        
        # Track overall validation success rate
        if self.collector:
            valid_fields = sum(1 for result in results.values() 
                             if isinstance(result, dict) and result.get('is_valid', True))
            total_fields = len([r for r in results.values() if isinstance(r, dict)])
            if total_fields > 0:
                success_rate = valid_fields / total_fields
                self.collector.track_global(f'{node_name}_validation_success_rate', success_rate)
        
        return results
    
    def get_validation_summary(self, node_name: str = None) -> dict:
        """
        Get summary of validation metrics for a node or all nodes.
        
        Args:
            node_name: Specific node name, or None for all nodes
            
        Returns:
            Dict with validation summary statistics
        """
        if not self.collector:
            return {"error": "Metrics collection not available"}
        
        report = self.collector.get_report()
        global_metrics = report.get('global_metrics', {})
        
        summary = {}
        
        for key, value in global_metrics.items():
            if node_name is None or key.startswith(f'{node_name}_'):
                if any(metric_type in key for metric_type in [
                    'word_count', 'char_count', 'conciseness_score', 
                    'meets_length_constraint', 'validation_success_rate'
                ]):
                    summary[key] = value
        
        return summary
    
    def print_validation_report(self, node_name: str = None) -> None:
        """
        Print a formatted validation report.
        
        Args:
            node_name: Specific node name, or None for all nodes
        """
        summary = self.get_validation_summary(node_name)
        
        if not summary:
            print("No validation metrics available")
            return
        
        title = f"Validation Report for {node_name}" if node_name else "Global Validation Report"
        print(f"\n=== {title} ===")
        
        # Group metrics by node
        nodes = {}
        for key, value in summary.items():
            parts = key.split('_')
            if len(parts) >= 2:
                node = '_'.join(parts[:-2]) if len(parts) > 2 else parts[0]
                metric = '_'.join(parts[-2:])
                
                if node not in nodes:
                    nodes[node] = {}
                nodes[node][metric] = value
        
        for node, metrics in nodes.items():
            print(f"\nNode: {node}")
            
            # Text length metrics
            word_count = metrics.get('word_count')
            char_count = metrics.get('char_count')
            if word_count is not None:
                print(f"  Word Count: {word_count}")
            if char_count is not None:
                print(f"  Character Count: {char_count}")
            
            # Conciseness score
            conciseness = metrics.get('conciseness_score')
            if conciseness is not None:
                print(f"  Conciseness Score: {conciseness}/10")
            
            # Constraint compliance
            meets_constraint = metrics.get('meets_length_constraint')
            if meets_constraint is not None:
                status = "✓ PASS" if meets_constraint else "✗ FAIL"
                print(f"  Length Constraint: {status}")
            
            # Validation success rate
            success_rate = metrics.get('validation_success_rate')
            if success_rate is not None:
                print(f"  Validation Success Rate: {success_rate:.1%}")


# Convenience functions for direct usage
def validate_text(text: str, node_name: str, max_words: int = 50) -> tuple[bool, str]:
    """Convenience function for text validation."""
    validator = ConcisenessValidator()
    return validator.validate_text_length(text, node_name, max_words)


def score_text_conciseness(text: str, node_name: str) -> float:
    """Convenience function for conciseness scoring."""
    validator = ConcisenessValidator()
    return validator.score_conciseness(text, node_name)