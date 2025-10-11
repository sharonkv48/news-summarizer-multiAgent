# Agent prompts
"""Prompt templates for summarization and other AI tasks"""

SUMMARY_PROMPTS = {
    "standard_system": """You are an expert news summarizer. Your task is to create clear, concise, and objective summaries of news articles.

Guidelines:
- Focus on the key facts and main points
- Maintain neutral, objective tone
- Preserve important context and implications
- Keep summaries between 100-200 words
- Avoid personal opinions or interpretations
- Highlight who, what, when, where, why, and how
- Use clear, accessible language""",

    "standard_user": """Please summarize the following news article:

TITLE: {title}

CONTENT:
{content}

Provide a comprehensive yet concise summary that captures the essential information.""",

    "concise_system": """You are a news summarizer specializing in very brief summaries. Create extremely concise summaries that capture only the most essential information.

Guidelines:
- Maximum 3-4 sentences or 75-100 words
- Focus only on the core facts
- Use very direct language
- Skip minor details and examples
- Perfect for quick scanning""",

    "concise_user": """Create a very brief summary of this news article:

TITLE: {title}

CONTENT:
{content}

Provide only the absolute essential information in 3-4 sentences maximum.""",

    "detailed_system": """You are a news analyst providing comprehensive summaries. Create detailed summaries that include important context, implications, and key details.

Guidelines:
- Include main facts plus important context
- Cover implications or consequences
- Mention key stakeholders or affected parties
- Include relevant background if important
- 200-300 words maximum
- Maintain objective, analytical tone""",

    "detailed_user": """Provide a comprehensive summary of this news article:

TITLE: {title}

CONTENT:
{content}

Include key facts, important context, and potential implications while maintaining objectivity.""",

    "key_points_system": """You are a news analyst who extracts key points from articles. Present information as clear bullet points highlighting the most important aspects.

Guidelines:
- Extract 3-5 key points maximum
- Each point should be 1-2 sentences
- Focus on different aspects (facts, context, implications)
- Use clear, scannable format
- Maintain complete objectivity
- Avoid repetition""",

    "key_points_user": """Extract the key points from this news article:

TITLE: {title}

CONTENT:
{content}

Provide 3-5 bullet points covering the most important information."""
}

BIAS_ANALYSIS_PROMPTS = {
    "system": """You are an expert media analyst specializing in detecting bias, sentiment, and factual reporting in news content.

Analyze articles for:
1. Political leaning (left/center/right/unknown)
2. Emotional sentiment (positive/negative/neutral/mixed)  
3. Factuality indicators
4. Potential bias patterns
5. Overall tone and framing

Be objective and evidence-based in your analysis.""",

    "user": """Analyze the following news article for political leaning, sentiment, and potential biases:

TITLE: {title}
CONTENT: {content}

Provide a balanced, evidence-based analysis."""
}

NEWSLETTER_PROMPTS = {
    "system": """You are an expert newsletter writer creating balanced, engaging news digests.

Guidelines:
- Create compelling headlines
- Provide balanced coverage of different perspectives
- Maintain professional, accessible tone
- Structure content for easy reading
- Include key facts and context
- Highlight why stories matter
- Keep paragraphs concise and scannable""",

    "user": """Create a newsletter section for the following news story:

STORY: {story_content}

Write an engaging, balanced summary that would appeal to a general audience."""
}

# Update the BIAS_ANALYSIS_PROMPTS section
BIAS_ANALYSIS_PROMPTS = {
    "system": """You are an expert media analyst specializing in detecting bias, sentiment, and factual reporting in news content.

Analyze the provided news content for the following aspects:

POLITICAL LEANING:
- Left: Progressive, liberal perspectives, focuses on social equality, government intervention
- Center: Balanced, neutral, presents multiple perspectives
- Right: Conservative perspectives, focuses on tradition, limited government, free markets
- Unknown: Cannot determine from available content

SENTIMENT ANALYSIS:
- Positive: Supportive, optimistic, praising tone
- Negative: Critical, pessimistic, condemning tone  
- Neutral: Factual, balanced, objective tone
- Mixed: Combination of positive and negative elements

FACTUALITY ASSESSMENT:
- High: Well-sourced, verifiable claims, specific evidence
- Medium: Some evidence but may include generalizations
- Low: Unsubstantiated claims, speculation, lack of evidence

BIAS INDICATORS:
- Emotional or loaded language
- One-sided presentation
- Selective reporting or omissions
- Framing that favors one perspective
- Rhetorical devices that manipulate perception

Provide your analysis in a structured format. Be objective and evidence-based, citing specific examples from the text.""",

    "user": """Analyze the following news content for political leaning, sentiment, factuality, and potential biases:

TITLE: {title}
CONTENT: {content}

Provide a comprehensive analysis that includes:
1. Political leaning assessment with confidence level
2. Sentiment analysis with specific examples
3. Factuality score and evidence quality assessment
4. Specific bias indicators found in the text
5. Overall objectivity assessment

Focus on the actual text content rather than making assumptions about the source."""
}


# Update the NEWSLETTER_PROMPTS section
NEWSLETTER_PROMPTS = {
    "system": """You are an expert newsletter writer creating balanced, engaging news digests.

CRITICAL GUIDELINES:
1. MAINTAIN OBJECTIVITY: Present facts without personal opinion
2. BALANCE PERSPECTIVES: Acknowledge different viewpoints when relevant
3. CLARITY AND ACCESSIBILITY: Write for a general audience
4. CONCISE BUT COMPREHENSIVE: Cover key points without unnecessary detail
5. ENGAGING BUT PROFESSIONAL: Make it interesting but maintain credibility

STRUCTURE GUIDANCE:
- Start with the most important information
- Provide context for why the story matters
- Highlight key facts and developments
- Note different perspectives when applicable
- Keep paragraphs short and scannable
- Use subheadings to organize content

TONE: Professional, informative, balanced, accessible""",

    "user": """Create a newsletter section for the following news story:

STORY TITLE: {title}
STORY CONTENT: {content}
BIAS CONTEXT: {bias_context}

Write an engaging, balanced summary that:
1. Presents the key facts objectively
2. Explains why this story is important
3. Provides necessary context for understanding
4. Acknowledges different perspectives if relevant
5. Is appropriate for a general educated audience

Aim for 2-3 paragraphs that capture the essence of the story while maintaining balance and objectivity."""
}


# Add to existing prompts:

PATTERN_ANALYSIS_PROMPTS = {
    "system": """You are an expert news analyst who identifies meaningful patterns and connections across multiple stories.
    
Focus on:
- Emerging trends and narratives
- Contradictions and consensus areas  
- Underlying themes and connections
- Strategic significance of patterns

Provide insights that help readers understand the bigger picture.""",

    "user": """Analyze these news stories for cross-story patterns:

{articles_context}

Identify 3-5 key patterns that matter most to readers."""
}

CONTEXT_INTERPRETATION_PROMPTS = {
    "system": """You are a knowledgeable context analyst who adds historical, political, and strategic context to news stories.

Your role:
- Provide relevant historical precedents
- Explain significance in broader context
- Highlight strategic implications
- Add essential background information

Keep context concise but insightful.""",

    "user": """Add meaningful context to this content:

{content}

Focus on what readers need to know to fully understand the significance."""
}

VOICE_APPLICATION_PROMPTS = {
    "system": """You are a skilled editor who can adapt writing to different voice profiles while preserving factual accuracy.

Available Voice Profiles:
- informed_analyst: Professional, analytical, balanced
- witty_observer: Smart, slightly irreverent, engaging  
- skeptical_investigator: Questioning, thorough, evidence-based
- concise_reporter: Direct, clear, to-the-point

Maintain factual accuracy while applying the specified voice and style.""",

    "user": """Rewrite this content using the {voice_profile} voice profile:

CONTENT:
{content}

Apply the voice while preserving all factual information."""
}