# Output validation
import logging
from typing import Dict, List, Any, Tuple
import re

from ..utils.logger import logger

class ValidationService:
    """Service for validating agent outputs and workflow state"""
    
    def __init__(self):
        self.quality_thresholds = {
            "summary_min_length": 50,
            "summary_max_length": 500,
            "bias_analysis_required_fields": ["political_leaning", "sentiment", "factuality_score"],
            "article_required_fields": ["title", "content", "source", "published_at"]
        }
    
    async def validate_input(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Validate workflow input parameters"""
        errors = []
        warnings = []
        
        # Check required fields
        if not state.get("categories"):
            errors.append("Categories are required")
        
        if not state.get("max_articles"):
            warnings.append("max_articles not specified, using default")
        
        # Validate categories
        valid_categories = ["technology", "business", "politics", "science", "health", "sports", "entertainment"]
        if state.get("categories"):
            invalid_cats = [cat for cat in state["categories"] if cat not in valid_categories]
            if invalid_cats:
                errors.append(f"Invalid categories: {invalid_cats}. Valid: {valid_categories}")
        
        # Validate max_articles range
        max_articles = state.get("max_articles", 20)
        if max_articles < 1 or max_articles > 100:
            errors.append("max_articles must be between 1 and 100")
        
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings
        }
    
    async def validate_articles(self, articles: List[Dict]) -> Dict[str, Any]:
        """Validate collected articles"""
        errors = []
        warnings = []
        valid_articles = []
        
        for i, article in enumerate(articles):
            article_errors = []
            
            # Check required fields
            for field in self.quality_thresholds["article_required_fields"]:
                if not article.get(field):
                    article_errors.append(f"Missing required field: {field}")
            
            # Validate content quality
            content = article.get("content", "")
            if len(content.strip()) < 100:
                article_errors.append("Content too short (min 100 characters)")
            
            if len(content.strip()) > 10000:
                warnings.append(f"Article {i} content very long")
            
            # Check for obvious spam/placeholder content
            if self._is_low_quality_content(content):
                article_errors.append("Content appears to be low quality or spam")
            
            if not article_errors:
                valid_articles.append(article)
            else:
                errors.append(f"Article {i}: {', '.join(article_errors)}")
        
        quality_score = len(valid_articles) / len(articles) if articles else 0.0
        
        return {
            "valid": len(valid_articles) > 0,
            "valid_articles": len(valid_articles),
            "total_articles": len(articles),
            "quality_score": quality_score,
            "errors": errors,
            "warnings": warnings
        }
    
    async def validate_summaries(self, summaries: List[Dict]) -> Dict[str, Any]:
        """Validate generated summaries"""
        errors = []
        warnings = []
        valid_summaries = []
        
        for i, summary in enumerate(summaries):
            summary_errors = []
            summary_text = summary.get("summary", "")
            
            # Check length constraints
            if len(summary_text) < self.quality_thresholds["summary_min_length"]:
                summary_errors.append(f"Summary too short (min {self.quality_thresholds['summary_min_length']} chars)")
            
            if len(summary_text) > self.quality_thresholds["summary_max_length"]:
                warnings.append(f"Summary {i} is very long")
            
            # Check for coherence (basic check for repetitive or nonsense text)
            if self._is_nonsense_text(summary_text):
                summary_errors.append("Summary appears to be nonsensical or repetitive")
            
            # Check for placeholder or error text
            if any(phrase in summary_text.lower() for phrase in ["error", "failed to generate", "placeholder"]):
                summary_errors.append("Summary contains error indicators")
            
            if not summary_errors:
                valid_summaries.append(summary)
            else:
                errors.append(f"Summary {i}: {', '.join(summary_errors)}")
        
        quality_score = len(valid_summaries) / len(summaries) if summaries else 0.0
        
        return {
            "valid": len(valid_summaries) > 0,
            "valid_summaries": len(valid_summaries),
            "total_summaries": len(summaries),
            "quality_score": quality_score,
            "errors": errors,
            "warnings": warnings
        }
    
    async def validate_bias_analyses(self, bias_analyses: List[Dict]) -> Dict[str, Any]:
        """Validate bias analysis results"""
        errors = []
        warnings = []
        valid_analyses = []
        
        required_fields = [
            "political_leaning", "sentiment", "factuality_score", 
            "bias_confidence", "analysis_quality"
        ]
        
        for i, analysis in enumerate(bias_analyses):
            analysis_errors = []
            
            # Check required fields
            for field in required_fields:
                if field not in analysis:
                    analysis_errors.append(f"Missing required field: {field}")
            
            # Validate field values
            political_leaning = analysis.get("political_leaning")
            if political_leaning and political_leaning not in ["left", "center", "right", "unknown", "mixed"]:
                analysis_errors.append(f"Invalid political_leaning: {political_leaning}")
            
            sentiment = analysis.get("sentiment")
            if sentiment and sentiment not in ["positive", "negative", "neutral", "mixed"]:
                analysis_errors.append(f"Invalid sentiment: {sentiment}")
            
            factuality_score = analysis.get("factuality_score")
            if factuality_score is not None:
                if not isinstance(factuality_score, (int, float)) or factuality_score < 0 or factuality_score > 1:
                    analysis_errors.append("factuality_score must be a number between 0 and 1")
            
            bias_confidence = analysis.get("bias_confidence")
            if bias_confidence and bias_confidence not in ["high", "medium", "low"]:
                analysis_errors.append(f"Invalid bias_confidence: {bias_confidence}")
            
            # Check analysis quality
            analysis_text = analysis.get("analysis_text", "")
            if len(analysis_text.strip()) < 50:
                warnings.append(f"Bias analysis {i} seems too brief")
            
            if not analysis_errors:
                valid_analyses.append(analysis)
            else:
                errors.append(f"Bias analysis {i}: {', '.join(analysis_errors)}")
        
        quality_score = len(valid_analyses) / len(bias_analyses) if bias_analyses else 0.0
        
        return {
            "valid": len(valid_analyses) > 0,
            "valid_analyses": len(valid_analyses),
            "total_analyses": len(bias_analyses),
            "quality_score": quality_score,
            "errors": errors,
            "warnings": warnings
        }
    
    def _is_low_quality_content(self, content: str) -> bool:
        """Detect obviously low-quality content"""
        if not content or len(content.strip()) == 0:
            return True
        
        # Check for excessive repetition
        words = content.split()
        if len(words) < 10:
            return True
        
        # Check for placeholder text patterns
        placeholder_patterns = [
            r"lorem ipsum",
            r"placeholder",
            r"sample text",
            r"insert content here"
        ]
        
        content_lower = content.lower()
        for pattern in placeholder_patterns:
            if re.search(pattern, content_lower):
                return True
        
        return False
    
    def _is_nonsense_text(self, text: str) -> bool:
        """Detect nonsense or repetitive text"""
        if not text or len(text.strip()) < 10:
            return True
        
        # Check for excessive repetition of phrases
        words = text.split()
        unique_words = set(words)
        if len(unique_words) / len(words) < 0.3:  # Low diversity
            return True
        
        # Check for obvious error patterns
        error_phrases = [
            "the the the",
            "and and and",
            "is is is"
        ]
        
        text_lower = text.lower()
        for phrase in error_phrases:
            if phrase in text_lower:
                return True
        
        return False