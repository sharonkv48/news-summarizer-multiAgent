import streamlit as st
import requests
import json
import time
import pandas as pd
import plotly.express as px
from datetime import datetime
import base64

# Page configuration
st.set_page_config(
    page_title="AI News Digest",
    page_icon="📰",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for minimalist white theme
st.markdown("""
<style>
    /* Main theme - Clean white with gray accents */
    .main {
        background-color: #ffffff;
    }
    
    .stApp {
        background-color: #ffffff;
    }
    
    /* Headers */
    h1, h2, h3 {
        color: #1a1a1a !important;
        font-weight: 700 !important;
        margin-bottom: 1rem !important;
    }
    
    /* Sidebar */
    .css-1d391kg {
        background-color: #f8f9fa;
    }
    
    /* Cards and containers */
    .newsletter-card {
        background-color: #ffffff;
        border: 1px solid #e0e0e0;
        border-radius: 8px;
        padding: 1.5rem;
        margin-bottom: 1rem;
        box-shadow: 0 1px 3px rgba(0,0,0,0.1);
    }
    
    .story-card {
        background-color: #fafafa;
        border-left: 4px solid #2c2c2c;
        padding: 1rem;
        margin: 0.5rem 0;
        border-radius: 4px;
    }
    
    /* Progress bars */
    .stProgress > div > div > div {
        background-color: #2c2c2c;
    }
    
    /* Buttons */
    .stButton > button {
        background-color: #2c2c2c;
        color: white;
        border: none;
        border-radius: 6px;
        padding: 0.5rem 1rem;
        font-weight: 600;
    }
    
    .stButton > button:hover {
        background-color: #404040;
        color: white;
    }
    
    /* Metrics */
    .stMetric {
        background-color: #f8f9fa;
        padding: 1rem;
        border-radius: 6px;
        border: 1px solid #e0e0e0;
    }
    
    /* Expanders */
    .streamlit-expanderHeader {
        background-color: #f8f9fa;
        border: 1px solid #e0e0e0;
        border-radius: 6px;
        font-weight: 600;
    }
    
    /* Link styling */
    a {
        color: #2c2c2c !important;
        text-decoration: none !important;
        font-weight: 600 !important;
    }
    
    a:hover {
        color: #404040 !important;
        text-decoration: underline !important;
    }
    
    /* Source link badges */
    .source-badge {
        background-color: #2c2c2c;
        color: white;
        padding: 0.25rem 0.5rem;
        border-radius: 4px;
        font-size: 0.8rem;
        text-decoration: none;
        display: inline-block;
    }
    
    .source-badge:hover {
        background-color: #404040;
        color: white;
        text-decoration: none;
    }
    
    /* Debug info styling */
    .debug-info {
        background-color: #fff3cd;
        border: 1px solid #ffeaa7;
        border-radius: 6px;
        padding: 1rem;
        margin: 0.5rem 0;
        font-family: monospace;
        font-size: 0.8rem;
    }
    
    /* Custom button styling */
    .custom-button {
        background-color: #2c2c2c;
        color: white;
        border: none;
        border-radius: 6px;
        padding: 0.5rem 1rem;
        font-weight: 600;
        text-decoration: none;
        display: inline-block;
        cursor: pointer;
        transition: background-color 0.3s;
    }
    
    .custom-button:hover {
        background-color: #404040;
        color: white;
        text-decoration: none;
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

def is_valid_url(url):
    """Validate URL format"""
    if not url:
        return False
    return url.startswith(('http://', 'https://'))

def render_sidebar(api_client):
    """Render the control panel sidebar"""
    with st.sidebar:
        st.markdown("## 🎛️ Configuration")
        
        # Category selection
        st.markdown("**Categories**")
        categories = st.multiselect(
            "Select topics",
            ["technology", "business", "politics", "science", "health", "sports", "entertainment"],
            default=["technology", "business"],
            label_visibility="collapsed"
        )
        
        # Article count
        st.markdown("**Article Count**")
        max_articles = st.slider(
            "Number of articles to process",
            3, 30, 10,
            label_visibility="collapsed"
        )
        
        # Newsletter template
        st.markdown("**Newsletter Style**")
        template = st.selectbox(
            "Choose newsletter format",
            ["balanced", "comprehensive", "executive", "pro_con"],
            label_visibility="collapsed"
        )
        
        # Generate button
        st.markdown("---")
        if st.button("🚀 Generate Newsletter", use_container_width=True):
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
        st.markdown("### ⏳ Generating Your Newsletter")
        
        # Progress steps
        steps = [
            ("📡 Collecting news articles", 0.25),
            ("📝 Summarizing content", 0.50),
            ("⚖️ Analyzing perspectives", 0.75),
            ("🎨 Creating newsletter", 1.0)
        ]
        
        for step_name, progress_value in steps:
            st.markdown(f"**{step_name}**")
            progress_bar = st.progress(0)
            
            # Simulate progress (replace with real WebSocket updates)
            for i in range(5):
                time.sleep(0.3)
                progress_bar.progress(min(progress_value * (i + 1) / 5, progress_value))
    
    return progress_placeholder

def render_newsletter_header(header_data):
    """Render newsletter header section"""
    if not header_data:
        return
    
    st.markdown(f"""
    <div style='background-color: #f8f9fa; padding: 2rem; border-radius: 8px; border: 1px solid #e0e0e0; margin-bottom: 2rem;'>
        <h1 style='margin: 0 0 1rem 0; color: #1a1a1a;'>{header_data.get('title', 'News Digest')}</h1>
        <p style='margin: 0 0 0.5rem 0; color: #404040; font-size: 1.1rem; line-height: 1.5;'>
            {header_data.get('overview', '')}
        </p>
        <p style='margin: 0; color: #666; font-weight: 600;'>
            {header_data.get('date', '')}
        </p>
    </div>
    """, unsafe_allow_html=True)

def render_top_stories(stories_data):
    """Render top stories section WITH BUTTONS ONLY"""
    if not stories_data or not stories_data.get('stories'):
        return
    
    st.markdown("## 📖 Top Stories")
    
    for i, story in enumerate(stories_data['stories'], 1):
        with st.container():
            # Get source URL
            source_url = story.get('source_url', '')
            
            st.markdown(f"""
            <div class='story-card'>
                <h3 style='margin: 0 0 0.5rem 0; color: #1a1a1a;'>{story.get('headline', '')}</h3>
                <p style='margin: 0; color: #666; font-size: 0.9rem;'>
                    Source: {story.get('original_source', 'Unknown')}
                </p>
            </div>
            """, unsafe_allow_html=True)
            
            # Story content in expander
            with st.expander("Read full story", expanded=False):
                col1, col2 = st.columns([3, 1])
                
                with col1:
                    st.markdown(f"**Summary**")
                    st.write(story.get('summary', ''))
                    
                    # Source information without link
                    source = story.get('original_source', 'Unknown')
                    st.markdown(f"**Source:** {source}")
                    
                    # Add direct URL button if available
                    if source_url:
                        st.markdown(f"""
                        <a href="{source_url}" target="_blank">
                            <button class="custom-button">
                                📖 Read Original Article
                            </button>
                        </a>
                        """, unsafe_allow_html=True)
                    else:
                        st.info("Source link not available")
                
                with col2:
                    # Bias indicators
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
    """Render quick briefs section WITH BUTTONS ONLY"""
    if not briefs_data or not briefs_data.get('briefs'):
        return
    
    st.markdown("## ⚡ Quick Briefs")
    
    for brief in briefs_data['briefs']:
        # Get source URL
        source_url = brief.get('source_url', '')
        
        col1, col2 = st.columns([3, 1])
        
        with col1:
            st.markdown(f"""
            <div style='background-color: #fafafa; padding: 1rem; margin: 0.5rem 0; border-radius: 6px; border-left: 3px solid #2c2c2c;'>
                <p style='margin: 0 0 0.25rem 0; font-weight: 600; color: #1a1a1a;'>
                    • {brief.get('headline', '')}
                </p>
                <p style='margin: 0 0 0.25rem 0; color: #404040;'>
                    {brief.get('brief', '')}
                </p>
                <p style='margin: 0; color: #666; font-size: 0.9rem;'>
                    Source: {brief.get('source', 'Unknown')}
                </p>
            </div>
            """, unsafe_allow_html=True)
        
        with col2:
            # Add clickable button if URL is available
            if source_url:
                st.markdown(f"""
                <div style='margin-top: 1rem;'>
                    <a href="{source_url}" target="_blank">
                        <button class="custom-button" style='width: 100%;'>
                            📖 Read Full Article
                        </button>
                    </a>
                </div>
                """, unsafe_allow_html=True)
            else:
                st.info("🔗 Link unavailable")

def render_analysis(analysis_data):
    """Render analysis section"""
    if not analysis_data:
        return
    
    st.markdown("## 🔍 Analysis & Insights")
    
    st.markdown(f"""
    <div style='background-color: #f8f9fa; padding: 1.5rem; border-radius: 6px; border: 1px solid #e0e0e0;'>
        <p style='margin: 0; color: #404040; line-height: 1.6;'>
            {analysis_data.get('content', 'No analysis available.')}
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    # Key takeaways
    takeaways = analysis_data.get('key_takeaways', [])
    if takeaways:
        st.markdown("**Key Points**")
        for takeaway in takeaways:
            st.markdown(f"• {takeaway}")

def render_analytics(bias_analyses, newsletter_data):
    """Render analytics dashboard WITH SOURCE INFO"""
    if not bias_analyses:
        return
    
    st.markdown("## 📊 Analytics")
    
    # Convert to DataFrame for easier plotting
    df = pd.DataFrame(bias_analyses)
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        # Political leaning distribution
        if 'political_leaning' in df.columns:
            leaning_counts = df['political_leaning'].value_counts()
            if not leaning_counts.empty:
                fig = px.pie(
                    values=leaning_counts.values, 
                    names=leaning_counts.index,
                    title="Political Perspectives",
                    color_discrete_sequence=['#2c2c2c', '#404040', '#666666', '#888888']
                )
                fig.update_traces(textposition='inside', textinfo='percent+label')
                st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        # Sentiment distribution
        if 'sentiment' in df.columns:
            sentiment_counts = df['sentiment'].value_counts()
            if not sentiment_counts.empty:
                fig = px.bar(
                    x=sentiment_counts.index, 
                    y=sentiment_counts.values,
                    title="Sentiment Analysis",
                    color=sentiment_counts.values,
                    color_continuous_scale=['#e0e0e0', '#2c2c2c']
                )
                fig.update_layout(showlegend=False, xaxis_title="", yaxis_title="Count")
                st.plotly_chart(fig, use_container_width=True)
    
    with col3:
        # Factuality scores
        if 'factuality_score' in df.columns:
            avg_factuality = df['factuality_score'].mean()
            st.metric(
                "Average Factuality", 
                f"{avg_factuality:.2f}",
                delta="High" if avg_factuality > 0.7 else "Medium" if avg_factuality > 0.5 else "Low"
            )
            
            # Perspective balance
            if 'political_leaning' in df.columns:
                left_count = (df['political_leaning'] == 'left').sum()
                right_count = (df['political_leaning'] == 'right').sum()
                center_count = (df['political_leaning'] == 'center').sum()
                
                balance_score = min(left_count, right_count) / max(left_count + right_count, 1)
                st.metric("Balance Score", f"{balance_score:.2f}")
    
    # Add source information table
    st.markdown("### 📋 Article Sources")
    
    # Extract source information from newsletter data
    sources_info = []
    sections = newsletter_data.get('sections', {})
    
    # Get sources from top stories
    for story in sections.get('top_stories', {}).get('stories', []):
        sources_info.append({
            'Headline': story.get('headline', '')[:50] + '...',
            'Source': story.get('original_source', 'Unknown'),
            'URL': story.get('source_url', 'Not available'),
            'Type': 'Top Story'
        })
    
    # Get sources from quick briefs
    for brief in sections.get('quick_briefs', {}).get('briefs', []):
        sources_info.append({
            'Headline': brief.get('headline', '')[:50] + '...',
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
    st.markdown("## 📤 Export Options")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("📄 Download JSON", use_container_width=True):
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
        if st.button("🌐 Download HTML", use_container_width=True):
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
        if st.button("📝 Download Markdown", use_container_width=True):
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
    
    # Initialize API client
    api_client = APIClient(FASTAPI_URL)
    
    # App header
    st.markdown("""
    <div style='text-align: center; margin-bottom: 2rem;'>
        <h1 style='margin: 0; color: #1a1a1a;'>📰 AI News Digest</h1>
        <p style='margin: 0.5rem 0 0 0; color: #666;'>Multi-agent generated balanced news coverage</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Sidebar controls
    generation_request = render_sidebar(api_client)
    
    # Main content area
    if generation_request:
        # Show progress and generate newsletter
        progress_placeholder = render_progress_indicator()
        
        # Generate digest
        result = api_client.generate_digest(**generation_request)
        
        # Clear progress indicator
        progress_placeholder.empty()
        
        if result and 'digest_id' in result:
            digest_id = result['digest_id']
            
            # Get the full digest data
            digest_data = api_client.get_digest(digest_id)
            
            if digest_data and 'newsletter' in digest_data:
                newsletter = digest_data['newsletter']
                
                # Render newsletter sections
                sections = newsletter.get('sections', {})
                
                # Header
                render_newsletter_header(sections.get('header', {}))
                
                # Top Stories
                render_top_stories(sections.get('top_stories', {}))
                
                # Quick Briefs
                render_quick_briefs(sections.get('quick_briefs', {}))
                
                # Analysis
                render_analysis(sections.get('analysis_insights', {}))
                
                # Analytics (if bias analyses available)
                if 'workflow_data' in digest_data:
                    bias_analyses = digest_data.get('bias_analyses', [])
                    if bias_analyses:
                        render_analytics(bias_analyses, newsletter)  # Pass newsletter data too
                
                # Export options
                render_export_options(digest_id, api_client)
                
            else:
                st.error("Failed to generate newsletter. Please try again.")
        else:
            st.error("Failed to start newsletter generation. Please check if the FastAPI server is running.")
    
    else:
        # Welcome screen
        st.markdown("""
        <div style='text-align: center; padding: 3rem 1rem; background-color: #f8f9fa; border-radius: 8px; border: 1px solid #e0e0e0;'>
            <h2 style='color: #1a1a1a;'>Welcome to AI News Digest</h2>
            <p style='color: #404040; margin-bottom: 2rem;'>
                Generate balanced, AI-powered news digests with multi-perspective analysis.
            </p>
            <div style='display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 1rem; text-align: left; max-width: 600px; margin: 0 auto;'>
                <div>
                    <h4 style='color: #1a1a1a;'>📡 Multi-Source</h4>
                    <p style='color: #666; margin: 0;'>Aggregate news from diverse sources</p>
                </div>
                <div>
                    <h4 style='color: #1a1a1a;'>⚖️ Balanced</h4>
                    <p style='color: #666; margin: 0;'>AI-powered bias detection and balancing</p>
                </div>
                <div>
                    <h4 style='color: #1a1a1a;'>📝 Summarized</h4>
                    <p style='color: #666; margin: 0;'>Concise, readable summaries</p>
                </div>
                <div>
                    <h4 style='color: #1a1a1a;'>🎨 Professional</h4>
                    <p style='color: #666; margin: 0;'>Clean, newsletter-style formatting</p>
                </div>
            </div>
            <p style='color: #666; margin-top: 2rem;'>
                Configure your preferences in the sidebar and click "Generate Newsletter" to get started.
            </p>
        </div>
        """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()