import streamlit as st
import requests
import json
import time
import pandas as pd
import plotly.express as px
from datetime import datetime
import plotly.graph_objects as go
import re

# Page configuration
st.set_page_config(
    page_title="AI News Digest",
    page_icon="📰",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Premium CSS styling
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
    
    * {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    }
    
    .main {
        background: linear-gradient(135deg, #f5f7fa 0%, #ffffff 100%);
        padding: 2rem 1rem;
    }
    
    .stApp {
        background: linear-gradient(135deg, #f5f7fa 0%, #ffffff 100%);
    }
    
    h1, h2, h3 {
        color: #0f172a !important;
        font-weight: 700 !important;
        letter-spacing: -0.02em !important;
    }
    
    h1 {
        font-size: 2.5rem !important;
        margin-bottom: 0.5rem !important;
    }
    
    h2 {
        font-size: 1.75rem !important;
        margin-top: 2rem !important;
        margin-bottom: 1rem !important;
    }
    
    h3 {
        font-size: 1.25rem !important;
        margin-bottom: 0.75rem !important;
    }
    
    /* Sidebar styling */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #1e293b 0%, #0f172a 100%);
        padding: 2rem 1rem;
    }
    
    [data-testid="stSidebar"] * {
        color: #e2e8f0 !important;
    }
    
    [data-testid="stSidebar"] .stMarkdown {
        color: #e2e8f0 !important;
    }
    
    [data-testid="stSidebar"] h2 {
        color: #ffffff !important;
        font-size: 1.25rem !important;
        margin-bottom: 1.5rem !important;
        padding-bottom: 0.75rem !important;
        border-bottom: 2px solid #334155;
    }
    
    [data-testid="stSidebar"] label {
        color: #cbd5e1 !important;
        font-weight: 500 !important;
        font-size: 0.875rem !important;
        text-transform: uppercase !important;
        letter-spacing: 0.05em !important;
    }
    
    /* Premium card styling */
    .newsletter-card {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 16px;
        padding: 2rem;
        margin-bottom: 1.5rem;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
        transition: all 0.3s ease;
    }
    
    .newsletter-card:hover {
        box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.1), 0 10px 10px -5px rgba(0, 0, 0, 0.04);
        transform: translateY(-2px);
    }
    
    .story-card {
        background: linear-gradient(135deg, #ffffff 0%, #f8fafc 100%);
        border-left: 4px solid #3b82f6;
        padding: 1.5rem;
        margin: 1rem 0;
        border-radius: 12px;
        box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
        transition: all 0.3s ease;
    }
    
    .story-card:hover {
        box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.1);
        transform: translateX(4px);
    }
    
    /* Button styling */
    .stButton > button {
        background: linear-gradient(135deg, #3b82f6 0%, #2563eb 100%);
        color: white;
        border: none;
        border-radius: 10px;
        padding: 0.75rem 1.5rem;
        font-weight: 600;
        font-size: 0.95rem;
        letter-spacing: 0.01em;
        transition: all 0.3s ease;
        box-shadow: 0 4px 6px -1px rgba(59, 130, 246, 0.3);
    }
    
    .stButton > button:hover {
        background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%);
        box-shadow: 0 10px 15px -3px rgba(59, 130, 246, 0.4);
        transform: translateY(-2px);
    }
    
    /* Custom action button */
    .action-button {
        background: linear-gradient(135deg, #3b82f6 0%, #2563eb 100%);
        color: white;
        border: none;
        border-radius: 10px;
        padding: 0.75rem 1.5rem;
        font-weight: 600;
        font-size: 0.9rem;
        text-decoration: none;
        display: inline-block;
        cursor: pointer;
        transition: all 0.3s ease;
        box-shadow: 0 4px 6px -1px rgba(59, 130, 246, 0.3);
    }
    
    .action-button:hover {
        background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%);
        box-shadow: 0 10px 15px -3px rgba(59, 130, 246, 0.4);
        transform: translateY(-2px);
        text-decoration: none;
        color: white;
    }
    
    /* Metric styling */
    [data-testid="stMetricValue"] {
        font-size: 2rem !important;
        font-weight: 700 !important;
        color: #0f172a !important;
    }
    
    [data-testid="stMetricLabel"] {
        font-size: 0.875rem !important;
        font-weight: 600 !important;
        color: #64748b !important;
        text-transform: uppercase !important;
        letter-spacing: 0.05em !important;
    }
    
    .stMetric {
        background: linear-gradient(135deg, #ffffff 0%, #f8fafc 100%);
        padding: 1.5rem;
        border-radius: 12px;
        border: 1px solid #e2e8f0;
        box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
    }
    
    /* Expander styling */
    .streamlit-expanderHeader {
        background: linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%);
        border: 1px solid #e2e8f0;
        border-radius: 10px;
        font-weight: 600;
        color: #0f172a !important;
        transition: all 0.3s ease;
    }
    
    .streamlit-expanderHeader:hover {
        background: linear-gradient(135deg, #f1f5f9 0%, #e2e8f0 100%);
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
    }
    
    /* Progress bar */
    .stProgress > div > div > div {
        background: linear-gradient(90deg, #3b82f6 0%, #2563eb 100%);
    }
    
    /* Link styling */
    a {
        color: #3b82f6 !important;
        text-decoration: none !important;
        font-weight: 500 !important;
        transition: color 0.3s ease;
    }
    
    a:hover {
        color: #2563eb !important;
    }
    
    /* Header section */
    .header-section {
        background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);
        padding: 3rem 2rem;
        border-radius: 20px;
        margin-bottom: 2rem;
        box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.1);
        color: white;
    }
    
    .header-section h1 {
        color: #ffffff !important;
        margin-bottom: 1rem !important;
    }
    
    .header-section p {
        color: #cbd5e1 !important;
        font-size: 1.1rem;
        line-height: 1.7;
    }
    
    /* Brief card */
    .brief-card {
        background: linear-gradient(135deg, #ffffff 0%, #f8fafc 100%);
        padding: 1.25rem;
        margin: 0.75rem 0;
        border-radius: 12px;
        border-left: 3px solid #3b82f6;
        box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
        transition: all 0.3s ease;
    }
    
    .brief-card:hover {
        box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.1);
        transform: translateX(4px);
    }
    
    /* Analysis section */
    .analysis-section {
        background: linear-gradient(135deg, #eff6ff 0%, #dbeafe 100%);
        padding: 2rem;
        border-radius: 16px;
        border: 1px solid #bfdbfe;
        margin: 1rem 0;
    }
    
    /* Welcome card */
    .welcome-card {
        text-align: center;
        padding: 4rem 2rem;
        background: linear-gradient(135deg, #ffffff 0%, #f8fafc 100%);
        border-radius: 20px;
        border: 1px solid #e2e8f0;
        box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.1);
    }
    
    .feature-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
        gap: 1.5rem;
        margin: 2rem 0;
        text-align: left;
    }
    
    .feature-item {
        background: linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%);
        padding: 1.5rem;
        border-radius: 12px;
        border: 1px solid #e2e8f0;
        transition: all 0.3s ease;
    }
    
    .feature-item:hover {
        transform: translateY(-4px);
        box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.1);
    }
    
    .feature-item h4 {
        color: #0f172a !important;
        font-size: 1.1rem !important;
        margin-bottom: 0.5rem !important;
    }
    
    .feature-item p {
        color: #64748b;
        margin: 0;
        line-height: 1.6;
    }
    
    /* Dataframe styling */
    [data-testid="stDataFrame"] {
        border-radius: 12px;
        overflow: hidden;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
    }
    
    /* Multiselect styling */
    [data-testid="stMultiSelect"] {
        background: rgba(255, 255, 255, 0.1);
        border-radius: 8px;
    }
    
    /* Slider styling */
    .stSlider {
        padding: 1rem 0;
    }
    
    /* Selectbox styling */
    .stSelectbox {
        margin-bottom: 1rem;
    }
    
    /* Source badge */
    .source-info {
        display: inline-block;
        background: linear-gradient(135deg, #f1f5f9 0%, #e2e8f0 100%);
        padding: 0.25rem 0.75rem;
        border-radius: 6px;
        font-size: 0.85rem;
        font-weight: 500;
        color: #475569;
        margin-top: 0.5rem;
    }
</style>
""", unsafe_allow_html=True)

# FastAPI base URL
FASTAPI_URL = "http://localhost:8000/api/v1"

class APIClient:
    def __init__(self, base_url):
        self.base_url = base_url
    
    def generate_digest(self, categories, max_articles, user_preferences):
        """Generate a new digest"""
        payload = {
            "categories": categories,
            "max_articles": max_articles,
            "user_preferences": user_preferences
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/digest",
                json=payload,
                headers={"Content-Type": "application/json"}
            )
            return response.json() if response.status_code == 200 else None
        except Exception as e:
            st.error(f"API Error: {e}")
            return None
    
    def get_digest(self, digest_id):
        """Get digest by ID"""
        try:
            response = requests.get(f"{self.base_url}/digest/{digest_id}")
            return response.json() if response.status_code == 200 else None
        except:
            return None
    
    def export_digest(self, digest_id, format_type):
        """Export digest in different formats"""
        try:
            response = requests.get(f"{self.base_url}/digest/{digest_id}/export?format={format_type}")
            return response.content if response.status_code == 200 else None
        except:
            return None

def clean_markdown_formatting(text):
    """Remove markdown formatting characters from text while preserving paragraph structure"""
    if not text:
        return text
    
    # Remove quotation marks from start and end
    text = re.sub(r'^["\']|["\']$', '', text.strip())
    
    # Remove markdown bold (**text**) but only for simple text, not headings
    text = text.replace('**', '')
    
    # Remove common prefixes
    prefixes_to_remove = ['Title:', 'Overview:', 'Headline:', 'Summary:']
    for prefix in prefixes_to_remove:
        text = text.replace(prefix, '').strip()
    
    # Remove duplicate titles (when title appears twice)
    lines = text.split('\n')
    if len(lines) > 1 and lines[0].strip() == lines[1].strip():
        text = lines[0].strip()
    
    return text

def clean_analysis_content(text):
    """Clean analysis content while preserving paragraph structure and making headings bold"""
    if not text:
        return text
    
    # Remove quotation marks from start and end
    text = re.sub(r'^["\']|["\']$', '', text.strip())
    
    # Define headings that should be bold
    headings_to_bold = [
        'Connecting the Dots:',
        'Broader Significance and Emerging Patterns',
        'Implications for Society and Future Trends', 
        'Forward-Looking Perspective',
        'Key Findings:',
        'Major Trends:',
        'Critical Insights:',
        'Strategic Implications:',
        'Future Outlook:',
        'Bridging Innovation with Public Policy'
    ]
    
    # Process each paragraph
    paragraphs = text.split('\n\n')
    cleaned_paragraphs = []
    
    for paragraph in paragraphs:
        paragraph = paragraph.strip()
        if not paragraph:
            continue
            
        # Check if this paragraph starts with any of our heading patterns
        is_heading = False
        for heading in headings_to_bold:
            if paragraph.startswith(heading):
                # Make the heading bold using markdown
                paragraph = f"**{paragraph}**"
                is_heading = True
                break
        
        # If it's a numbered heading (like "1. Globalization")
        if not is_heading and re.match(r'^\d+\.\s+[A-Z]', paragraph):
            paragraph = f"**{paragraph}**"
            is_heading = True
            
        cleaned_paragraphs.append(paragraph)
    
    # Join paragraphs back with double line breaks
    text = '\n\n'.join(cleaned_paragraphs)
    
    return text

def extract_clean_title(title_text):
    """Extract and clean the main title, removing duplicate titles and quotation marks"""
    if not title_text:
        return "News Digest"
    
    # Remove quotation marks
    title_text = re.sub(r'^["\']|["\']$', '', title_text.strip())
    
    # Split by newlines and take only the first line as the main title
    lines = title_text.split('\n')
    main_title = lines[0].strip()
    
    # Remove markdown formatting
    main_title = clean_markdown_formatting(main_title)
    
    # Remove date suffixes if they exist
    main_title = re.sub(r' - \w+ \d{1,2}, \d{4}$', '', main_title)
    main_title = re.sub(r' \d{1,2}/\d{1,2}/\d{4}$', '', main_title)
    
    return main_title

def display_newsletter(newsletter_data):
    """Display newsletter with progressive disclosure - basic sections first, enhanced analysis collapsible"""
    sections = newsletter_data.get('sections', {})
    
    # Always show basic sections
    if 'header' in sections:
        st.header(sections['header'].get('title', 'News Digest'))
        st.write(sections['header'].get('overview', ''))
    
    # Top Stories (Summaries)
    if 'top_stories' in sections:
        st.subheader("📰 Top Stories")
        for story in sections['top_stories'].get('stories', []):
            st.write(f"**{story.get('headline', '')}**")
            st.write(story.get('summary', ''))
            st.write("---")
    
    # Quick Briefs
    if 'quick_briefs' in sections:
        st.subheader("📋 Quick Briefs") 
        for brief in sections['quick_briefs'].get('briefs', []):
            st.write(f"• **{brief.get('headline', '')}**: {brief.get('brief', '')}")
    
    # Analysis & Insights (Existing)
    if 'analysis_insights' in sections:
        st.subheader("🔍 Analysis & Insights")
        st.write(sections['analysis_insights'].get('content', ''))
    
    # Enhanced Analysis (Collapsible)
    if 'enhanced_analysis' in sections:
        enhanced_section = sections['enhanced_analysis']
        
        # Create expandable section
        with st.expander(f"🚀 Enhanced Analysis ({enhanced_section.get('summary', 'Deep Insights')})", expanded=False):
            st.markdown(enhanced_section.get('content', ''))
            
            # Show what's included
            sections_included = enhanced_section.get('sections_included', {})
            if any(sections_included.values()):
                st.caption("Includes: " + ", ".join(
                    [key.replace('_', ' ').title() 
                     for key, included in sections_included.items() 
                     if included]
                ))

def render_sidebar(api_client):
    """Render the control panel sidebar"""
    with st.sidebar:
        st.markdown("## Control Panel")
        
        st.markdown("**News Categories**")
        categories = st.multiselect(
            "Select topics",
            ["technology", "business", "politics", "science", "health", "sports", "entertainment"],
            default=["technology", "business"],
            label_visibility="collapsed"
        )
        
        st.markdown("**Article Limit**")
        max_articles = st.slider(
            "Number of articles",
            3, 30, 10,
            label_visibility="collapsed"
        )
        
        st.markdown("**Newsletter Format**")
        template = st.selectbox(
            "Template style",
            ["balanced", "comprehensive", "executive", "pro_con"],
            label_visibility="collapsed"
        )
        
        st.markdown("---")
        if st.button("Generate Newsletter", use_container_width=True):
            return {
                "categories": categories,
                "max_articles": max_articles,
                "user_preferences": {"newsletter_template": template}
            }
    
    return None

def render_progress_indicator():
    """Show progress during generation"""
    progress_placeholder = st.empty()
    
    with progress_placeholder.container():
        st.markdown("### Generating Your Newsletter")
        
        steps = [
            ("Collecting news articles", 0.25),
            ("Summarizing content", 0.50),
            ("Analyzing perspectives", 0.75),
            ("Creating newsletter", 1.0)
        ]
        
        for step_name, progress_value in steps:
            st.markdown(f"**{step_name}**")
            progress_bar = st.progress(0)
            
            for i in range(5):
                time.sleep(0.3)
                progress_bar.progress(min(progress_value * (i + 1) / 5, progress_value))
    
    return progress_placeholder

def render_newsletter_header(header_data):
    """Render newsletter header section"""
    if not header_data:
        return
    
    # Clean the title and overview from markdown formatting
    raw_title = header_data.get('title', 'News Digest')
    title = extract_clean_title(raw_title)
    overview = clean_markdown_formatting(header_data.get('overview', ''))
    date = header_data.get('date', '')
    
    st.markdown(f"""
    <div class='header-section'>
        <h1>{title}</h1>
        <p style='font-size: 1.1rem; line-height: 1.7; margin-bottom: 0.5rem;'>
            {overview}
        </p>
        <p style='font-size: 0.9rem; font-weight: 600; color: #94a3b8; margin: 0;'>
            {date}
        </p>
    </div>
    """, unsafe_allow_html=True)

def render_top_stories(stories_data):
    """Render top stories section"""
    if not stories_data or not stories_data.get('stories'):
        return
    
    st.markdown("## Top Stories")
    
    for i, story in enumerate(stories_data['stories'], 1):
        # Clean markdown from headline
        headline = extract_clean_title(story.get('headline', ''))
        source_url = story.get('source_url', '')
        
        st.markdown(f"""
        <div class='story-card'>
            <h3 style='margin: 0 0 0.75rem 0; color: #0f172a;'>{headline}</h3>
            <div class='source-info'>
                {story.get('original_source', 'Unknown Source')}
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        with st.expander("Read full story", expanded=False):
            col1, col2 = st.columns([3, 1])
            
            with col1:
                st.markdown("**Summary**")
                # Clean markdown from summary
                summary = clean_markdown_formatting(story.get('summary', ''))
                st.write(summary)
                
                source = story.get('original_source', 'Unknown')
                st.markdown(f"**Source:** {source}")
                
                if source_url:
                    st.markdown(f"""
                    <a href="{source_url}" target="_blank">
                        <button class="action-button">
                            Read Original Article
                        </button>
                    </a>
                    """, unsafe_allow_html=True)
                else:
                    st.info("Source link not available")
            
            with col2:
                bias = story.get('bias_indicators', {})
                if bias:
                    st.markdown("**Analysis**")
                    
                    leaning = bias.get('leaning', 'unknown')
                    sentiment = bias.get('sentiment', 'neutral')
                    factuality = bias.get('factuality', 0.5)
                    
                    st.metric("Perspective", leaning.title())
                    st.metric("Sentiment", sentiment.title())
                    st.metric("Factuality", f"{factuality:.1f}")

def render_quick_briefs(briefs_data):
    """Render quick briefs section"""
    if not briefs_data or not briefs_data.get('briefs'):
        return
    
    st.markdown("## Quick Briefs")
    
    for brief in briefs_data['briefs']:
        # Clean markdown from headline and brief
        headline = extract_clean_title(brief.get('headline', ''))
        brief_text = clean_markdown_formatting(brief.get('brief', ''))
        source_url = brief.get('source_url', '')
        
        col1, col2 = st.columns([3, 1])
        
        with col1:
            st.markdown(f"""
            <div class='brief-card'>
                <p style='margin: 0 0 0.5rem 0; font-weight: 600; color: #0f172a; font-size: 1rem;'>
                    {headline}
                </p>
                <p style='margin: 0 0 0.5rem 0; color: #475569; line-height: 1.6;'>
                    {brief_text}
                </p>
                <div class='source-info'>
                    {brief.get('source', 'Unknown Source')}
                </div>
            </div>
            """, unsafe_allow_html=True)
        
        with col2:
            if source_url:
                st.markdown(f"""
                <div style='margin-top: 1rem;'>
                    <a href="{source_url}" target="_blank">
                        <button class="action-button" style='width: 100%;'>
                            Read Full Article
                        </button>
                    </a>
                </div>
                """, unsafe_allow_html=True)
            else:
                st.info("Link unavailable")

def render_analysis(analysis_data):
    """Render analysis section"""
    if not analysis_data:
        return
    
    st.markdown("## Analysis & Insights")
    
    # Clean analysis content while preserving paragraph structure and making headings bold
    content = clean_analysis_content(analysis_data.get('content', 'No analysis available.'))
    
    # Use st.markdown to render the content with proper markdown formatting
    st.markdown(f"""
    <div class='analysis-section'>
        <div style='color: #0f172a; line-height: 1.7; font-size: 1rem;'>
    """, unsafe_allow_html=True)
    
    # Render the content using st.markdown to process the markdown formatting
    st.markdown(content)
    
    st.markdown("""
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    takeaways = analysis_data.get('key_takeaways', [])
    if takeaways:
        st.markdown("**Key Points**")
        for takeaway in takeaways:
            # Clean markdown from each takeaway
            clean_takeaway = clean_markdown_formatting(takeaway)
            st.markdown(f"• {clean_takeaway}")

def render_enhanced_analysis(enhanced_section):
    """Render enhanced analysis section as collapsible content"""
    if not enhanced_section:
        return
    
    # Create expandable section
    with st.expander(f"🚀 Enhanced Analysis ({enhanced_section.get('summary', 'Deep Insights')})", expanded=False):
        st.markdown(enhanced_section.get('content', ''))
        
        # Show what's included
        sections_included = enhanced_section.get('sections_included', {})
        if any(sections_included.values()):
            st.caption("Includes: " + ", ".join(
                [key.replace('_', ' ').title() 
                 for key, included in sections_included.items() 
                 if included]
            ))

def render_analytics(bias_analyses, newsletter_data):
    """Render analytics dashboard"""
    if not bias_analyses:
        return
    
    st.markdown("## Analytics Dashboard")
    
    df = pd.DataFrame(bias_analyses)
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if 'political_leaning' in df.columns:
            leaning_counts = df['political_leaning'].value_counts()
            if not leaning_counts.empty:
                fig = px.pie(
                    values=leaning_counts.values, 
                    names=leaning_counts.index,
                    title="Political Perspectives",
                    color_discrete_sequence=['#3b82f6', '#60a5fa', '#93c5fd', '#bfdbfe']
                )
                fig.update_traces(textposition='inside', textinfo='percent+label')
                fig.update_layout(
                    font=dict(family="Inter, sans-serif"),
                    paper_bgcolor='rgba(0,0,0,0)',
                    plot_bgcolor='rgba(0,0,0,0)'
                )
                st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        if 'sentiment' in df.columns:
            sentiment_counts = df['sentiment'].value_counts()
            if not sentiment_counts.empty:
                fig = px.bar(
                    x=sentiment_counts.index, 
                    y=sentiment_counts.values,
                    title="Sentiment Analysis",
                    color=sentiment_counts.values,
                    color_continuous_scale=['#dbeafe', '#3b82f6']
                )
                fig.update_layout(
                    showlegend=False, 
                    xaxis_title="", 
                    yaxis_title="Count",
                    font=dict(family="Inter, sans-serif"),
                    paper_bgcolor='rgba(0,0,0,0)',
                    plot_bgcolor='rgba(0,0,0,0)'
                )
                st.plotly_chart(fig, use_container_width=True)
    
    with col3:
        if 'factuality_score' in df.columns:
            avg_factuality = df['factuality_score'].mean()
            st.metric(
                "Average Factuality", 
                f"{avg_factuality:.2f}",
                delta="High" if avg_factuality > 0.7 else "Medium" if avg_factuality > 0.5 else "Low"
            )
            
            if 'political_leaning' in df.columns:
                left_count = (df['political_leaning'] == 'left').sum()
                right_count = (df['political_leaning'] == 'right').sum()
                center_count = (df['political_leaning'] == 'center').sum()
                
                balance_score = min(left_count, right_count) / max(left_count + right_count, 1)
                st.metric("Balance Score", f"{balance_score:.2f}")
    
    st.markdown("### Article Sources")
    
    sources_info = []
    sections = newsletter_data.get('sections', {})
    
    for story in sections.get('top_stories', {}).get('stories', []):
        # Clean markdown from headline
        headline = extract_clean_title(story.get('headline', ''))
        sources_info.append({
            'Headline': headline[:50] + '...' if len(headline) > 50 else headline,
            'Source': story.get('original_source', 'Unknown'),
            'URL': story.get('source_url', 'Not available'),
            'Type': 'Top Story'
        })
    
    for brief in sections.get('quick_briefs', {}).get('briefs', []):
        # Clean markdown from headline
        headline = extract_clean_title(brief.get('headline', ''))
        sources_info.append({
            'Headline': headline[:50] + '...' if len(headline) > 50 else headline,
            'Source': brief.get('source', 'Unknown'),
            'URL': brief.get('source_url', 'Not available'),
            'Type': 'Quick Brief'
        })
    
    if sources_info:
        sources_df = pd.DataFrame(sources_info)
        st.dataframe(
            sources_df,
            use_container_width=True,
            hide_index=True,
            column_config={
                "URL": st.column_config.LinkColumn(
                    "URL",
                    display_text="Open Link"
                )
            }
        )
    else:
        st.info("No source information available.")

def render_export_options(digest_id, api_client):
    """Render export options"""
    st.markdown("## Export Options")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("Download JSON", use_container_width=True):
            file_content = api_client.export_digest(digest_id, "json")
            if file_content:
                st.download_button(
                    label="Save JSON File",
                    data=file_content,
                    file_name=f"{digest_id}_newsletter.json",
                    mime="application/json",
                    use_container_width=True
                )
    
    with col2:
        if st.button("Download HTML", use_container_width=True):
            file_content = api_client.export_digest(digest_id, "html")
            if file_content:
                st.download_button(
                    label="Save HTML File",
                    data=file_content,
                    file_name=f"{digest_id}_newsletter.html",
                    mime="text/html",
                    use_container_width=True
                )
    
    with col3:
        if st.button("Download Markdown", use_container_width=True):
            file_content = api_client.export_digest(digest_id, "markdown")
            if file_content:
                st.download_button(
                    label="Save Markdown File",
                    data=file_content,
                    file_name=f"{digest_id}_newsletter.md",
                    mime="text/markdown",
                    use_container_width=True
                )

def main():
    """Main Streamlit application"""
    
    api_client = APIClient(FASTAPI_URL)
    
    st.markdown("""
    <div style='text-align: center; margin-bottom: 3rem;'>
        <h1 style='margin: 0; color: #0f172a; font-size: 3rem;'>AI News Digest</h1>
        <p style='margin: 0.5rem 0 0 0; color: #64748b; font-size: 1.1rem;'>Multi-agent generated balanced news coverage</p>
    </div>
    """, unsafe_allow_html=True)
    
    generation_request = render_sidebar(api_client)
    
    if generation_request:
        progress_placeholder = render_progress_indicator()
        
        result = api_client.generate_digest(**generation_request)
        
        progress_placeholder.empty()
        
        if result and 'digest_id' in result:
            digest_id = result['digest_id']
            
            digest_data = api_client.get_digest(digest_id)
            
            if digest_data and 'newsletter' in digest_data:
                newsletter = digest_data['newsletter']
                
                # 🛠️ FIX: Add None check for newsletter before accessing .get()
                if newsletter and isinstance(newsletter, dict):
                    sections = newsletter.get('sections', {})
                    
                    # Use the new display_newsletter function for progressive disclosure
                    display_newsletter(newsletter)
                    
                    # Enhanced analysis section (collapsible)
                    if 'enhanced_analysis' in sections:
                        render_enhanced_analysis(sections['enhanced_analysis'])
                    
                    # Analytics dashboard
                    if 'workflow_data' in digest_data:
                        bias_analyses = digest_data.get('bias_analyses', [])
                        if bias_analyses:
                            render_analytics(bias_analyses, newsletter)
                    
                    # Export options
                    render_export_options(digest_id, api_client)
                    
                else:
                    st.error("❌ Newsletter data is invalid or empty. Please try generating again.")
                    
            else:
                st.error("❌ Failed to generate newsletter. Please check if the FastAPI server is running.")
        else:
            st.error("❌ Failed to start newsletter generation. Please check your connection and try again.")
    
    else:
        st.markdown("""
        <div class='welcome-card'>
            <h2 style='color: #0f172a; font-size: 2rem; margin-bottom: 1rem;'>Welcome to AI News Digest</h2>
            <p style='color: #475569; margin-bottom: 2rem; font-size: 1.1rem;'>
                Generate balanced, AI-powered news digests with multi-perspective analysis.
            </p>
            <div class='feature-grid' style='max-width: 800px; margin: 2rem auto;'>
                <div class='feature-item'>
                    <h4>Multi-Source</h4>
                    <p>Aggregate news from diverse sources</p>
                </div>
                <div class='feature-item'>
                    <h4>Balanced</h4>
                    <p>AI-powered bias detection and balancing</p>
                </div>
                <div class='feature-item'>
                    <h4>Summarized</h4>
                    <p>Concise, readable summaries</p>
                </div>
                <div class='feature-item'>
                    <h4>Professional</h4>
                    <p>Clean, newsletter-style formatting</p>
                </div>
            </div>
            <p style='color: #64748b; margin-top: 2rem; font-size: 1rem;'>
                Configure your preferences in the sidebar and click "Generate Newsletter" to get started.
            </p>
        </div>
        """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()