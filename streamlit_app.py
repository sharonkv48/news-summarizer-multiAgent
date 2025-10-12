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

# Minimalist Premium CSS
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
    
    * {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    }
    
    /* Background */
    .main {
        background: #fafafa;
        padding: 2rem 1rem;
    }
    
    .stApp {
        background: #fafafa;
    }
    
    /* Typography */
    h1, h2, h3 {
        color: #1a1a1a !important;
        font-weight: 600 !important;
        letter-spacing: -0.02em !important;
    }
    
    h1 {
        font-size: 2.25rem !important;
        margin-bottom: 0.5rem !important;
    }
    
    h2 {
        font-size: 1.5rem !important;
        margin-top: 2.5rem !important;
        margin-bottom: 1.25rem !important;
        font-weight: 500 !important;
    }
    
    h3 {
        font-size: 1.125rem !important;
        margin-bottom: 0.75rem !important;
        font-weight: 500 !important;
    }
    
    /* Sidebar - Minimalist */
    [data-testid="stSidebar"] {
        background: #ffffff;
        border-right: 1px solid #e5e5e5;
        padding: 2rem 1.5rem;
    }
    
    [data-testid="stSidebar"] * {
        color: #404040 !important;
    }
    
    [data-testid="stSidebar"] h2 {
        color: #1a1a1a !important;
        font-size: 1.125rem !important;
        margin-bottom: 1.5rem !important;
        padding-bottom: 0.75rem !important;
        border-bottom: 1px solid #e5e5e5;
        font-weight: 600 !important;
    }
    
    [data-testid="stSidebar"] label {
        color: #737373 !important;
        font-weight: 500 !important;
        font-size: 0.8125rem !important;
        text-transform: uppercase !important;
        letter-spacing: 0.05em !important;
    }
    
    /* Minimalist Hovering Cards */
    .newsletter-card {
        background: #ffffff;
        border: 1px solid #e5e5e5;
        border-radius: 12px;
        padding: 2rem;
        margin-bottom: 1.5rem;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        position: relative;
    }
    
    .newsletter-card:hover {
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.08);
        transform: translateY(-4px);
        border-color: #d4d4d4;
    }
    
    .story-card {
        background: #ffffff;
        border: 1px solid #e5e5e5;
        padding: 1.5rem;
        margin: 1rem 0;
        border-radius: 10px;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        position: relative;
        overflow: hidden;
    }
    
    .story-card::before {
        content: '';
        position: absolute;
        left: 0;
        top: 0;
        height: 100%;
        width: 3px;
        background: #1a1a1a;
        transform: scaleY(0);
        transition: transform 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    }
    
    .story-card:hover {
        box-shadow: 0 6px 20px rgba(0, 0, 0, 0.06);
        transform: translateX(4px);
        border-color: #d4d4d4;
    }
    
    .story-card:hover::before {
        transform: scaleY(1);
    }
    
    /* Minimalist Buttons */
    .stButton > button {
        background: #1a1a1a;
        color: white;
        border: none;
        border-radius: 8px;
        padding: 0.75rem 1.5rem;
        font-weight: 500;
        font-size: 0.9375rem;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        box-shadow: none;
    }
    
    .stButton > button:hover {
        background: #404040;
        transform: translateY(-1px);
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.12);
    }
    
    /* Action Button */
    .action-button {
        background: #1a1a1a;
        color: white;
        border: none;
        border-radius: 8px;
        padding: 0.625rem 1.25rem;
        font-weight: 500;
        font-size: 0.875rem;
        text-decoration: none;
        display: inline-block;
        cursor: pointer;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    }
    
    .action-button:hover {
        background: #404040;
        transform: translateY(-1px);
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.12);
        text-decoration: none;
        color: white;
    }
    
    /* Metrics */
    [data-testid="stMetricValue"] {
        font-size: 1.875rem !important;
        font-weight: 600 !important;
        color: #1a1a1a !important;
    }
    
    [data-testid="stMetricLabel"] {
        font-size: 0.8125rem !important;
        font-weight: 500 !important;
        color: #737373 !important;
        text-transform: uppercase !important;
        letter-spacing: 0.05em !important;
    }
    
    .stMetric {
        background: #ffffff;
        padding: 1.5rem;
        border-radius: 10px;
        border: 1px solid #e5e5e5;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    }
    
    .stMetric:hover {
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.06);
        transform: translateY(-2px);
    }
    
    /* Expander */
    .streamlit-expanderHeader {
        background: #ffffff;
        border: 1px solid #e5e5e5;
        border-radius: 8px;
        font-weight: 500;
        color: #1a1a1a !important;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    }
    
    .streamlit-expanderHeader:hover {
        background: #f5f5f5;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
    }
    
    /* Progress Bar */
    .stProgress > div > div > div {
        background: #1a1a1a;
    }
    
    /* Links */
    a {
        color: #1a1a1a !important;
        text-decoration: none !important;
        font-weight: 500 !important;
        transition: color 0.2s ease;
        border-bottom: 1px solid transparent;
    }
    
    a:hover {
        color: #404040 !important;
        border-bottom: 1px solid #404040;
    }
    
    /* Header Section */
    .header-section {
        background: #ffffff;
        padding: 3rem 2.5rem;
        border-radius: 16px;
        margin-bottom: 2.5rem;
        border: 1px solid #e5e5e5;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    }
    
    .header-section:hover {
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.08);
    }
    
    .header-section h1 {
        color: #1a1a1a !important;
        margin-bottom: 1rem !important;
    }
    
    .header-section p {
        color: #525252 !important;
        font-size: 1.0625rem;
        line-height: 1.7;
    }
    
    /* Brief Card */
    .brief-card {
        background: #ffffff;
        padding: 1.25rem;
        margin: 0.75rem 0;
        border-radius: 10px;
        border: 1px solid #e5e5e5;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        position: relative;
    }
    
    .brief-card::before {
        content: '';
        position: absolute;
        left: 0;
        top: 0;
        height: 100%;
        width: 2px;
        background: #1a1a1a;
        transform: scaleY(0);
        transition: transform 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    }
    
    .brief-card:hover {
        box-shadow: 0 6px 20px rgba(0, 0, 0, 0.06);
        transform: translateX(4px);
        border-color: #d4d4d4;
    }
    
    .brief-card:hover::before {
        transform: scaleY(1);
    }
    
    /* Analysis Section */
    .analysis-section {
        background: #ffffff;
        padding: 2rem;
        border-radius: 12px;
        border: 1px solid #e5e5e5;
        margin: 1rem 0;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    }
    
    .analysis-section:hover {
        box-shadow: 0 6px 20px rgba(0, 0, 0, 0.06);
    }
    
    /* Welcome Card */
    .welcome-card {
        text-align: center;
        padding: 4rem 2rem;
        background: #ffffff;
        border-radius: 16px;
        border: 1px solid #e5e5e5;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    }
    
    .welcome-card:hover {
        box-shadow: 0 12px 32px rgba(0, 0, 0, 0.08);
    }
    
    .feature-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
        gap: 1.5rem;
        margin: 2.5rem 0;
        text-align: left;
    }
    
    .feature-item {
        background: #ffffff;
        padding: 1.5rem;
        border-radius: 10px;
        border: 1px solid #e5e5e5;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    }
    
    .feature-item:hover {
        transform: translateY(-6px);
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.08);
        border-color: #d4d4d4;
    }
    
    .feature-item h4 {
        color: #1a1a1a !important;
        font-size: 1.0625rem !important;
        margin-bottom: 0.5rem !important;
        font-weight: 600 !important;
    }
    
    .feature-item p {
        color: #525252;
        margin: 0;
        line-height: 1.6;
        font-size: 0.9375rem;
    }
    
    /* Source Badge */
    .source-info {
        display: inline-block;
        background: #f5f5f5;
        padding: 0.25rem 0.75rem;
        border-radius: 6px;
        font-size: 0.8125rem;
        font-weight: 500;
        color: #525252;
        margin-top: 0.5rem;
        transition: all 0.2s ease;
    }
    
    .source-info:hover {
        background: #e5e5e5;
    }
    
    /* DataFrame Styling */
    [data-testid="stDataFrame"] {
        border-radius: 10px;
        overflow: hidden;
        border: 1px solid #e5e5e5;
    }
    
    /* Remove default Streamlit padding/margins */
    .block-container {
        padding-top: 3rem;
        padding-bottom: 3rem;
    }
    
    /* Divider */
    hr {
        border: none;
        border-top: 1px solid #e5e5e5;
        margin: 2rem 0;
    }
</style>
""", unsafe_allow_html=True)

# FastAPI base URL
FASTAPI_URL = "http://localhost:8000/api/v1"

class APIClient:
    def __init__(self, base_url):
        self.base_url = base_url
    
    def generate_digest(self, categories, max_articles, user_preferences, email=None):
        """Generate a new digest with optional email"""
        payload = {
            "categories": categories,
            "max_articles": max_articles,
            "user_preferences": user_preferences
        }
        
        # NEW: Add email to payload if provided
        if email:
            payload["email"] = email
        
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
    
    text = re.sub(r'^["\']|["\']$', '', text.strip())
    text = text.replace('**', '')
    
    prefixes_to_remove = ['Title:', 'Overview:', 'Headline:', 'Summary:']
    for prefix in prefixes_to_remove:
        text = text.replace(prefix, '').strip()
    
    lines = text.split('\n')
    if len(lines) > 1 and lines[0].strip() == lines[1].strip():
        text = lines[0].strip()
    
    return text

def clean_analysis_content(text):
    """Clean analysis content while preserving paragraph structure and making headings bold"""
    if not text:
        return text
    
    text = re.sub(r'^["\']|["\']$', '', text.strip())
    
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
    
    paragraphs = text.split('\n\n')
    cleaned_paragraphs = []
    
    for paragraph in paragraphs:
        paragraph = paragraph.strip()
        if not paragraph:
            continue
            
        is_heading = False
        for heading in headings_to_bold:
            if paragraph.startswith(heading):
                paragraph = f"**{paragraph}**"
                is_heading = True
                break
        
        if not is_heading and re.match(r'^\d+\.\s+[A-Z]', paragraph):
            paragraph = f"**{paragraph}**"
            is_heading = True
            
        cleaned_paragraphs.append(paragraph)
    
    text = '\n\n'.join(cleaned_paragraphs)
    
    return text

def extract_clean_title(title_text):
    """Extract and clean the main title, removing duplicate titles and quotation marks"""
    if not title_text:
        return "News Digest"
    
    title_text = re.sub(r'^["\']|["\']$', '', title_text.strip())
    lines = title_text.split('\n')
    main_title = lines[0].strip()
    main_title = clean_markdown_formatting(main_title)
    main_title = re.sub(r' - \w+ \d{1,2}, \d{4}$', '', main_title)
    main_title = re.sub(r' \d{1,2}/\d{1,2}/\d{4}$', '', main_title)
    
    return main_title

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
        
        # NEW: Email Delivery Section
        st.markdown("---")
        st.markdown("**📧 Email Delivery**")
        email = st.text_input(
            "Enter email (optional)",
            placeholder="your.email@example.com",
            label_visibility="collapsed"
        )
        
        # Enhanced Options
        st.markdown("---")
        st.markdown("**Enhanced Options**")
        
        voice_profile = st.selectbox(
            "Editorial Voice",
            ["informed_analyst", "witty_observer", "skeptical_investigator", "concise_reporter"],
            index=0,
            label_visibility="collapsed"
        )
        
        st.markdown("---")
        
        # Generate button
        if st.button("🚀 Generate Newsletter", use_container_width=True):
            return {
                "categories": categories,
                "max_articles": max_articles,
                "user_preferences": {
                    "newsletter_template": template,
                    "voice_profile": voice_profile
                },
                "email": email if email else None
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
    
    raw_title = header_data.get('title', 'News Digest')
    title = extract_clean_title(raw_title)
    overview = clean_markdown_formatting(header_data.get('overview', ''))
    date = header_data.get('date', '')
    
    st.markdown(f"""
    <div class='header-section'>
        <h1>{title}</h1>
        <p style='font-size: 1.0625rem; line-height: 1.7; margin-bottom: 0.5rem; color: #525252;'>
            {overview}
        </p>
        <p style='font-size: 0.875rem; font-weight: 500; color: #737373; margin: 0;'>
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
        headline = extract_clean_title(story.get('headline', ''))
        source_url = story.get('source_url', '')
        
        st.markdown(f"""
        <div class='story-card'>
            <h3 style='margin: 0 0 0.75rem 0; color: #1a1a1a;'>{headline}</h3>
            <div class='source-info'>
                {story.get('original_source', 'Unknown Source')}
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        with st.expander("Read full story", expanded=False):
            col1, col2 = st.columns([3, 1])
            
            with col1:
                st.markdown("**Summary**")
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
        headline = extract_clean_title(brief.get('headline', ''))
        brief_text = clean_markdown_formatting(brief.get('brief', ''))
        source_url = brief.get('source_url', '')
        
        col1, col2 = st.columns([3, 1])
        
        with col1:
            st.markdown(f"""
            <div class='brief-card'>
                <p style='margin: 0 0 0.5rem 0; font-weight: 600; color: #1a1a1a; font-size: 1rem;'>
                    {headline}
                </p>
                <p style='margin: 0 0 0.5rem 0; color: #525252; line-height: 1.6;'>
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
                            Read More
                        </button>
                    </a>
                </div>
                """, unsafe_allow_html=True)

def render_analysis(analysis_data):
    """Render analysis section"""
    if not analysis_data:
        return
    
    st.markdown("## Analysis & Insights")
    
    content = clean_analysis_content(analysis_data.get('content', 'No analysis available.'))
    
    st.markdown(f"""
    <div class='analysis-section'>
        <div style='color: #1a1a1a; line-height: 1.7; font-size: 1rem;'>
    """, unsafe_allow_html=True)
    
    st.markdown(content)
    
    st.markdown("""
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    takeaways = analysis_data.get('key_takeaways', [])
    if takeaways:
        st.markdown("**Key Points**")
        for takeaway in takeaways:
            clean_takeaway = clean_markdown_formatting(takeaway)
            st.markdown(f"• {clean_takeaway}")

def render_enhanced_analysis(enhanced_section):
    """Render enhanced analysis section as collapsible content"""
    if not enhanced_section:
        return
    
    with st.expander(f"🚀 Enhanced Analysis ({enhanced_section.get('summary', 'Deep Insights')})", expanded=False):
        st.markdown(enhanced_section.get('content', ''))
        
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
                    color_discrete_sequence=['#1a1a1a', '#404040', '#737373', '#a3a3a3']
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
                    color_continuous_scale=['#e5e5e5', '#1a1a1a']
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
        headline = extract_clean_title(story.get('headline', ''))
        sources_info.append({
            'Headline': headline[:50] + '...' if len(headline) > 50 else headline,
            'Source': story.get('original_source', 'Unknown'),
            'URL': story.get('source_url', 'Not available'),
            'Type': 'Top Story'
        })
    
    for brief in sections.get('quick_briefs', {}).get('briefs', []):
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
        <h1 style='margin: 0; color: #1a1a1a; font-size: 2.5rem; font-weight: 600;'>AI News Digest</h1>
        <p style='margin: 0.5rem 0 0 0; color: #737373; font-size: 1.0625rem; font-weight: 400;'>Multi-agent generated balanced news coverage</p>
    </div>
    """, unsafe_allow_html=True)
    
    generation_request = render_sidebar(api_client)
    
    if generation_request:
        progress_placeholder = render_progress_indicator()
        
        # NEW: Extract email from request
        email = generation_request.pop('email', None)
        
        result = api_client.generate_digest(**generation_request, email=email)
        
        progress_placeholder.empty()
        
        if result and 'digest_id' in result:
            digest_id = result['digest_id']
            
            # NEW: Show email status
            if email:
                if result.get('email_sent'):
                    st.success(f"📧 Newsletter will be delivered to: {email}")
                else:
                    st.warning(f"⚠️ Newsletter generated but email delivery failed for: {email}")
            
            digest_data = api_client.get_digest(digest_id)
            
            if digest_data and 'newsletter' in digest_data:
                newsletter = digest_data['newsletter']
                
                if newsletter and isinstance(newsletter, dict):
                    sections = newsletter.get('sections', {})
                    
                    # Header
                    if 'header' in sections:
                        render_newsletter_header(sections['header'])
                    
                    # Top Stories
                    if 'top_stories' in sections:
                        render_top_stories(sections['top_stories'])
                    
                    # Quick Briefs
                    if 'quick_briefs' in sections:
                        render_quick_briefs(sections['quick_briefs'])
                    
                    # Analysis
                    if 'analysis_insights' in sections:
                        render_analysis(sections['analysis_insights'])
                    
                    # Enhanced analysis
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
            <h2 style='color: #1a1a1a; font-size: 1.875rem; font-weight: 600; margin-bottom: 1rem;'>Welcome to AI News Digest</h2>
            <p style='color: #525252; margin-bottom: 2.5rem; font-size: 1.0625rem; line-height: 1.6;'>
                Generate balanced, AI-powered news digests with multi-perspective analysis and email delivery.
            </p>
            <div class='feature-grid' style='max-width: 900px; margin: 2.5rem auto;'>
                <div class='feature-item'>
                    <h4>Multi-Source</h4>
                    <p>Aggregate news from diverse sources</p>
                </div>
                <div class='feature-item'>
                    <h4>Balanced</h4>
                    <p>AI-powered bias detection and balancing</p>
                </div>
                <div class='feature-item'>
                    <h4>Email Delivery</h4>
                    <p>Receive newsletters directly in your inbox</p>
                </div>
                <div class='feature-item'>
                    <h4>Professional</h4>
                    <p>Clean, newsletter-style formatting</p>
                </div>
            </div>
            <p style='color: #737373; margin-top: 2.5rem; font-size: 0.9375rem;'>
                Configure your preferences in the sidebar and click "Generate Newsletter" to get started.
            </p>
        </div>
        """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()