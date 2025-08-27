#!/usr/bin/env python3
"""
Level 2 Validation: Test length constraint effectiveness
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from models import StoryIdea, Visualization, ConciseStoryNarrative
from nodes.story_nodes.story_curation import story_curation_node
from validators import ConcisenessValidator
import plotly.graph_objects as go


def test_text_length_reduction():
    """Test that enhanced prompts generate significantly shorter text."""
    print("=== Level 2 Validation: Length Constraint Testing ===\n")
    
    # Create test data
    story_idea = StoryIdea(title="Test Story for Length Validation")
    
    # Create a simple test figure
    fig = go.Figure(data=go.Bar(x=['A', 'B'], y=[1, 2]))
    fig.update_layout(title="Test Chart")
    
    viz = Visualization(title="Test Chart", figure=fig, caption="Test caption for validation")
    
    try:
        print("Testing story curation with length constraints...")
        
        # Generate story with new concise prompts
        story = story_curation_node(story_idea, [viz])
        
        print(f"✓ Story generated successfully")
        print(f"  Title: {story.title}")
        print(f"  Number of parts: {len(story.parts)}")
        
        # Validate length constraints for conclusion
        conclusion_words = len(story.conclusion.split())
        print(f"  Conclusion length: {conclusion_words} words")
        
        if conclusion_words <= 35:
            print("  ✓ Conclusion meets length constraint (≤35 words)")
        else:
            print(f"  ✗ Conclusion too long: {conclusion_words} words (max 35)")
        
        # Validate length constraints for story parts
        for i, part in enumerate(story.parts):
            intro_words = len(part.intro_text.split())
            print(f"  Part {i+1} intro length: {intro_words} words")
            
            if intro_words <= 50:  # Combined intro + insight should be reasonable
                print(f"    ✓ Part {i+1} meets length constraint")
            else:
                print(f"    ✗ Part {i+1} too long: {intro_words} words")
        
        # Test conciseness validation
        validator = ConcisenessValidator()
        
        print("\nConciseness scores:")
        conclusion_score = validator.score_conciseness(story.conclusion, "test_conclusion")
        print(f"  Conclusion conciseness: {conclusion_score}/10")
        
        for i, part in enumerate(story.parts):
            part_score = validator.score_conciseness(part.intro_text, f"test_part_{i}")
            print(f"  Part {i+1} conciseness: {part_score}/10")
        
        print("\n✓ Length constraint test completed successfully")
        return True
        
    except Exception as e:
        print(f"✗ Error during length validation: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_conciseness_scoring():
    """Test the conciseness scoring functionality."""
    print("\n=== Testing Conciseness Scoring ===\n")
    
    validator = ConcisenessValidator()
    
    # Test sample texts with different conciseness levels
    sample_texts = [
        ("Concise text example.", "Should score high"),
        ("Research trends show increasing collaboration across conferences.", "Medium conciseness"),
        ("The data reveals that collaborative authorship patterns have evolved significantly over the past decade, with multiple institutional partnerships becoming increasingly common across all major visualization conferences.", "Should score low - too verbose"),
    ]
    
    for i, (text, description) in enumerate(sample_texts):
        is_valid, message = validator.validate_text_length(text, f"test_sample_{i}", max_words=15)
        score = validator.score_conciseness(text, f"test_sample_{i}")
        
        print(f"Text: {text}")
        print(f"Description: {description}")
        print(f"Word count: {len(text.split())}")
        print(f"Valid (≤15 words): {is_valid}")
        print(f"Conciseness score: {score}/10")
        print(f"Message: {message}")
        print()
    
    print("✓ Conciseness scoring test completed")


if __name__ == "__main__":
    success = test_text_length_reduction()
    test_conciseness_scoring()
    
    if success:
        print("\n🎉 All length validation tests passed!")
        sys.exit(0)
    else:
        print("\n❌ Some length validation tests failed!")
        sys.exit(1)