#!/usr/bin/env python3
"""
Level 3 Validation: Content quality preservation test
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from models import StoryIdea
from nodes.story_idea_generation import story_idea_generation_node
from validators import ConcisenessValidator


def test_content_quality():
    """Verify that shorter text maintains insight quality."""
    print("=== Level 3 Validation: Content Quality Preservation Test ===\n")
    
    try:
        # Generate story ideas with new concise prompts
        print("Testing story idea generation quality...")
        story_ideas = story_idea_generation_node(num_stories_ideas=3)
        
        print(f"✓ Generated {len(story_ideas)} story ideas")
        
        # Analyze quality metrics
        validator = ConcisenessValidator()
        quality_metrics = []
        
        for i, story_idea in enumerate(story_ideas):
            print(f"\nStory {i+1}:")
            print(f"  Title: {story_idea.title}")
            
            # Check length constraints
            word_count = len(story_idea.title.split())
            print(f"  Word count: {word_count}")
            
            # Validate length constraint (10 words max)
            is_valid, message = validator.validate_text_length(
                story_idea.title, f"story_idea_{i}", max_words=10
            )
            print(f"  Length constraint: {'✓ PASS' if is_valid else '✗ FAIL'} - {message}")
            
            # Score conciseness
            conciseness_score = validator.score_conciseness(story_idea.title, f"story_idea_{i}")
            print(f"  Conciseness score: {conciseness_score}/10")
            
            # Quality assessment criteria
            quality_indicators = {
                'has_action_words': any(word in story_idea.title.lower() for word in 
                                       ['trends', 'patterns', 'analysis', 'evolution', 'impact', 'collaboration']),
                'specific_domain': any(word in story_idea.title.lower() for word in 
                                      ['vis', 'visualization', 'conference', 'research', 'citation']),
                'clear_focus': len(story_idea.title.split()) <= 10 and len(story_idea.title.split()) >= 3,
                'actionable': not story_idea.title.lower().startswith(('the', 'a', 'an')) or 
                             any(word in story_idea.title.lower() for word in ['how', 'why', 'what', 'when'])
            }
            
            quality_score = sum(quality_indicators.values()) / len(quality_indicators)
            quality_metrics.append({
                'title': story_idea.title,
                'word_count': word_count,
                'conciseness_score': conciseness_score,
                'quality_score': quality_score,
                'meets_constraints': is_valid
            })
            
            print(f"  Quality indicators:")
            for indicator, value in quality_indicators.items():
                status = '✓' if value else '✗'
                print(f"    {status} {indicator.replace('_', ' ').title()}")
            print(f"  Overall quality score: {quality_score:.1%}")
        
        # Overall assessment
        print(f"\n=== Overall Assessment ===")
        avg_conciseness = sum(m['conciseness_score'] for m in quality_metrics) / len(quality_metrics)
        avg_quality = sum(m['quality_score'] for m in quality_metrics) / len(quality_metrics)
        constraint_compliance = sum(m['meets_constraints'] for m in quality_metrics) / len(quality_metrics)
        
        print(f"Average conciseness score: {avg_conciseness:.1f}/10")
        print(f"Average quality score: {avg_quality:.1%}")
        print(f"Length constraint compliance: {constraint_compliance:.1%}")
        
        # Success criteria
        success_criteria = {
            'conciseness_threshold': avg_conciseness >= 7.0,
            'quality_threshold': avg_quality >= 0.6,
            'constraint_compliance': constraint_compliance >= 0.8
        }
        
        print(f"\nSuccess criteria:")
        for criterion, passed in success_criteria.items():
            status = '✓ PASS' if passed else '✗ FAIL'
            print(f"  {status} {criterion.replace('_', ' ').title()}")
        
        overall_success = all(success_criteria.values())
        
        if overall_success:
            print(f"\n✅ Content quality preservation test PASSED")
            print(f"   Concise prompts maintain high quality while reducing length")
        else:
            print(f"\n❌ Content quality preservation test FAILED")
            print(f"   Some quality metrics below acceptable thresholds")
        
        return overall_success
        
    except Exception as e:
        print(f"✗ Error during content quality validation: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_insight_quality_examples():
    """Test specific insight quality with example comparisons."""
    print(f"\n=== Insight Quality Examples ===\n")
    
    validator = ConcisenessValidator()
    
    # Compare verbose vs concise titles
    examples = [
        {
            'verbose': "A Comprehensive Analysis of the Evolution of Collaborative Authorship Patterns in IEEE VIS Conference Publications Over the Past Three Decades",
            'concise': "Evolution of VIS Collaborative Authorship Patterns",
            'description': "Collaborative patterns analysis"
        },
        {
            'verbose': "An In-Depth Investigation into the Citation Impact and Academic Influence Patterns of Award-Winning Research Papers Published in Major Visualization Conferences",
            'concise': "Citation Impact of Award-Winning VIS Papers",
            'description': "Citation impact analysis"
        },
        {
            'verbose': "Temporal Trends and Emerging Research Directions in Data Visualization as Evidenced by Publication Topics and Keywords Analysis Across Multiple Conference Venues",
            'concise': "Emerging VIS Research Trends Analysis",
            'description': "Research trends identification"
        }
    ]
    
    for i, example in enumerate(examples):
        print(f"Example {i+1}: {example['description']}")
        
        # Verbose version metrics
        verbose_words = len(example['verbose'].split())
        verbose_score = validator.score_conciseness(example['verbose'], f"verbose_{i}")
        
        # Concise version metrics
        concise_words = len(example['concise'].split())
        concise_score = validator.score_conciseness(example['concise'], f"concise_{i}")
        
        reduction = ((verbose_words - concise_words) / verbose_words) * 100
        
        print(f"  Verbose ({verbose_words} words): {example['verbose'][:60]}...")
        print(f"    Conciseness score: {verbose_score}/10")
        print(f"  Concise ({concise_words} words): {example['concise']}")
        print(f"    Conciseness score: {concise_score}/10")
        print(f"  Length reduction: {reduction:.1f}%")
        print(f"  Quality preserved: {'✓ Yes' if concise_score >= verbose_score and concise_words <= 10 else '✗ No'}")
        print()
    
    print("✓ Insight quality examples completed")


if __name__ == "__main__":
    success = test_content_quality()
    test_insight_quality_examples()
    
    if success:
        print("\n🎉 Content quality preservation validated!")
        sys.exit(0)
    else:
        print("\n❌ Content quality preservation needs improvement!")
        sys.exit(1)