import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from datetime import datetime, timedelta
import re
from collections import Counter
import warnings
warnings.filterwarnings('ignore')

# Set page configuration
st.set_page_config(
    page_title="McDonald's Feedback Analytics",
    page_icon="🍔",
    layout="wide"
)

class ReviewAnalyzer:
    def __init__(self, df):
        self.df = df
        # Ensure date column is properly formatted
        self.df['date'] = pd.to_datetime(self.df['date'], errors='coerce')
        # Remove any rows with invalid dates
        self.df = self.df.dropna(subset=['date'])
        self.df['month'] = self.df['date'].dt.to_period('M')
        
    def categorize_sentiment(self, rating):
        try:
            rating = float(rating)
            if rating >= 4.5:
                return 'Positive'
            elif rating >= 3:
                return 'Neutral'
            else:
                return 'Negative'
        except:
            return 'Neutral'
    
    def extract_topics(self, text):
        topics = []
        if pd.isna(text):
            return topics
            
        text_lower = str(text).lower()
        
        # Service related
        service_keywords = ['service', 'staff', 'wait', 'order', 'queue', 'billing', 'management', 'counter']
        if any(keyword in text_lower for keyword in service_keywords):
            topics.append('service')
        
        # Food quality
        food_keywords = ['burger', 'chicken', 'fries', 'taste', 'food', 'quality', 'fresh', 'stale', 'meal', 'delicious']
        if any(keyword in text_lower for keyword in food_keywords):
            topics.append('food_quality')
        
        # Ambience
        ambience_keywords = ['ambience', 'atmosphere', 'clean', 'space', 'floor', 'ac', 'cooling', 'place', 'environment']
        if any(keyword in text_lower for keyword in ambience_keywords):
            topics.append('ambience')
        
        # Staff specific
        staff_keywords = ['durga', 'sowmiya', 'akalya', 'eswari', 'prince', 'chandru', 'employee', 'worker', 'attendant']
        if any(keyword in text_lower for keyword in staff_keywords):
            topics.append('staff')
        
        # Pricing
        pricing_keywords = ['price', 'cost', 'money', 'expensive', 'affordable', 'worth', 'value']
        if any(keyword in text_lower for keyword in pricing_keywords):
            topics.append('pricing')
        
        # Hygiene
        hygiene_keywords = ['clean', 'hygiene', 'mosquito', 'fly', 'smell', 'poisoning', 'dirty', 'untidy']
        if any(keyword in text_lower for keyword in hygiene_keywords):
            topics.append('hygiene')
        
        # Wait time
        wait_keywords = ['wait', 'delay', 'slow', 'quick', 'fast', 'minute', 'hour', 'time']
        if any(keyword in text_lower for keyword in wait_keywords):
            topics.append('wait_time')
            
        return list(set(topics))
    
    def get_sentiment_stats(self):
        self.df['sentiment'] = self.df['rating'].apply(self.categorize_sentiment)
        sentiment_counts = self.df['sentiment'].value_counts()
        return sentiment_counts
    
    def get_topic_analysis(self):
        self.df['topics'] = self.df['Review'].apply(self.extract_topics)
        
        # Flatten topics
        all_topics = []
        for topics in self.df['topics']:
            all_topics.extend(topics)
        
        topic_counts = Counter(all_topics)
        return topic_counts
    
    def get_staff_mentions(self):
        staff_mentions = {}
        staff_names = ['durga', 'sowmiya', 'akalya', 'eswari', 'prince', 'chandru', 'venkatesh', 'kaviyan']
        
        for staff in staff_names:
            count = self.df['Review'].astype(str).str.lower().str.contains(staff).sum()
            if count > 0:
                staff_mentions[staff.title()] = count
        
        return staff_mentions
    
    def generate_recommendations(self):
        # Analyze current data for targeted recommendations
        sentiment_stats = self.get_sentiment_stats()
        topic_counts = self.get_topic_analysis()
        
        recommendations = {
            "🚀 Immediate Actions (1-2 weeks)": [
                "Implement daily food temperature checks for chicken products",
                "Staff retraining on customer service and order management",
                "Enhanced pest control measures for mosquitoes and flies",
                "Create peak hour crowd management protocol"
            ],
            "📈 Short-term (1 month)": [
                "Establish staff recognition program for frequently praised employees",
                "Improve AC maintenance schedule for better cooling",
                "Optimize kiosk payment process to reduce queues",
                "Implement food quality feedback system"
            ],
            "📊 Medium-term (2-3 months)": [
                "Menu optimization based on popular burger items",
                "Staff cross-training for better peak hour coverage",
                "Parking area management system",
                "Digital ordering app integration"
            ],
            "🎯 Long-term (6+ months)": [
                "Infrastructure upgrade for better ventilation",
                "Expanded seating capacity planning",
                "Localized menu innovations for Madurai market",
                "Sustainability initiatives"
            ]
        }
        
        # Add specific recommendations based on analysis
        if topic_counts.get('food_quality', 0) > 10:
            recommendations["🚀 Immediate Actions (1-2 weeks)"].append(
                "Urgent review of chicken supply chain and cooking processes"
            )
            
        if topic_counts.get('service', 0) > 15:
            recommendations["🚀 Immediate Actions (1-2 weeks)"].append(
                "Immediate customer service training for all front-line staff"
            )
            
        if topic_counts.get('hygiene', 0) > 5:
            recommendations["🚀 Immediate Actions (1-2 weeks)"].append(
                "Deep cleaning schedule and hygiene audit"
            )
            
        return recommendations

def create_sentiment_chart(analyzer):
    sentiment_counts = analyzer.get_sentiment_stats()
    
    fig = px.pie(
        values=sentiment_counts.values,
        names=sentiment_counts.index,
        title="Sentiment Distribution",
        color=sentiment_counts.index,
        color_discrete_map={'Positive': '#2E8B57', 'Neutral': '#FFD700', 'Negative': '#DC143C'}
    )
    fig.update_traces(textposition='inside', textinfo='percent+label')
    return fig

def create_topic_chart(analyzer):
    topic_counts = analyzer.get_topic_analysis()
    
    if not topic_counts:
        # Create empty chart if no topics found
        fig = px.bar(title="No Topics Found in Current Filter")
        return fig
        
    fig = px.bar(
        x=list(topic_counts.keys()),
        y=list(topic_counts.values()),
        title="Topic Frequency Analysis",
        labels={'x': 'Topics', 'y': 'Frequency'},
        color=list(topic_counts.values()),
        color_continuous_scale='Viridis'
    )
    fig.update_layout(xaxis_tickangle=-45)
    return fig

def create_trend_chart(df):
    if df.empty:
        fig = px.line(title="No Data Available for Selected Period")
        return fig
        
    df = df.copy()
    df['date'] = pd.to_datetime(df['date'])
    df['week'] = df['date'].dt.isocalendar().week
    df['year'] = df['date'].dt.year
    df['year_week'] = df['year'].astype(str) + '-W' + df['week'].astype(str).str.zfill(2)
    
    weekly_avg = df.groupby('year_week')['rating'].mean().reset_index()
    
    if len(weekly_avg) < 2:
        fig = px.line(weekly_avg, x='year_week', y='rating', title="Weekly Rating Trends")
        fig.update_layout(xaxis_title="Week", yaxis_title="Average Rating")
        return fig
    
    fig = px.line(
        weekly_avg,
        x='year_week',
        y='rating',
        title="Weekly Rating Trends",
        markers=True
    )
    fig.update_layout(xaxis_title="Week", yaxis_title="Average Rating", xaxis_tickangle=-45)
    return fig

def create_staff_chart(analyzer):
    staff_mentions = analyzer.get_staff_mentions()
    
    if not staff_mentions:
        return None
        
    fig = px.bar(
        x=list(staff_mentions.keys()),
        y=list(staff_mentions.values()),
        title="Staff Recognition Frequency",
        labels={'x': 'Staff Members', 'y': 'Number of Mentions'},
        color=list(staff_mentions.values()),
        color_continuous_scale='Blues'
    )
    return fig

def create_rating_distribution(df):
    if df.empty:
        fig = px.histogram(title="No Data Available")
        return fig
        
    fig = px.histogram(
        df, 
        x='rating',
        title="Rating Distribution",
        nbins=5,
        color='rating',
        color_discrete_sequence=px.colors.sequential.Viridis
    )
    fig.update_layout(xaxis_title="Rating", yaxis_title="Count")
    return fig

def main():
    st.title("🍔 McDonald's Madurai - Customer Feedback Analytics Dashboard")
    
    # Load data
    @st.cache_data
    def load_data():
        try:
            # Try to load the CSV file
            df = pd.read_csv('google_reviews_processed.csv')
            
            # Ensure required columns exist
            required_columns = ['rating', 'date', 'Review']
            if not all(col in df.columns for col in required_columns):
                st.error(f"CSV file must contain columns: {required_columns}")
                return pd.DataFrame()
                
            # Clean the data
            df['rating'] = pd.to_numeric(df['rating'], errors='coerce')
            df['date'] = pd.to_datetime(df['date'], errors='coerce')
            df = df.dropna(subset=['rating', 'date', 'Review'])
            
            return df
            
        except FileNotFoundError:
            st.error("File 'google_reviews_processed.csv' not found. Please ensure it's in the same directory.")
            return pd.DataFrame()
        except Exception as e:
            st.error(f"Error loading data: {str(e)}")
            return pd.DataFrame()
    
    df = load_data()
    
    if df.empty:
        st.warning("No data loaded. Please check your CSV file.")
        return
    
    # Initialize analyzer
    analyzer = ReviewAnalyzer(df)
    
    # Sidebar
    st.sidebar.title("Dashboard Controls")
    st.sidebar.markdown("### Filter Options")
    
    # Date range filter
    min_date = df['date'].min().date()
    max_date = df['date'].max().date()
    
    col1, col2 = st.sidebar.columns(2)
    with col1:
        start_date = st.date_input("Start Date", min_date, min_value=min_date, max_value=max_date)
    with col2:
        end_date = st.date_input("End Date", max_date, min_value=min_date, max_value=max_date)
    
    # Convert to datetime for comparison
    start_dt = pd.to_datetime(start_date)
    end_dt = pd.to_datetime(end_date)
    
    # Filter data - FIXED COMPARISON
    mask = (df['date'] >= start_dt) & (df['date'] <= end_dt)
    filtered_df = df.loc[mask]
    filtered_analyzer = ReviewAnalyzer(filtered_df)
    
    # Key Metrics
    st.subheader("📊 Key Performance Indicators")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        avg_rating = filtered_df['rating'].mean()
        st.metric("Average Rating", f"{avg_rating:.2f} ⭐", delta=None)
    
    with col2:
        total_reviews = len(filtered_df)
        st.metric("Total Reviews", total_reviews)
    
    with col3:
        positive_reviews = len(filtered_df[filtered_df['rating'] >= 4])
        positive_pct = (positive_reviews / total_reviews * 100) if total_reviews > 0 else 0
        st.metric("Positive Reviews (4-5⭐)", positive_reviews, f"{positive_pct:.1f}%")
    
    with col4:
        negative_reviews = len(filtered_df[filtered_df['rating'] <= 2])
        negative_pct = (negative_reviews / total_reviews * 100) if total_reviews > 0 else 0
        st.metric("Negative Reviews (1-2⭐)", negative_reviews, f"{negative_pct:.1f}%")
    
    # Charts Row 1
    st.subheader("📈 Analytics Overview")
    col1, col2 = st.columns(2)
    
    with col1:
        sentiment_fig = create_sentiment_chart(filtered_analyzer)
        st.plotly_chart(sentiment_fig, use_container_width=True)
    
    with col2:
        rating_fig = create_rating_distribution(filtered_df)
        st.plotly_chart(rating_fig, use_container_width=True)
    
    # Charts Row 2
    col1, col2 = st.columns(2)
    
    with col1:
        topic_fig = create_topic_chart(filtered_analyzer)
        st.plotly_chart(topic_fig, use_container_width=True)
    
    with col2:
        trend_fig = create_trend_chart(filtered_df)
        st.plotly_chart(trend_fig, use_container_width=True)
    
    # Charts Row 3
    col1, col2 = st.columns(2)
    
    with col1:
        staff_fig = create_staff_chart(filtered_analyzer)
        if staff_fig:
            st.plotly_chart(staff_fig, use_container_width=True)
        else:
            st.info("👥 No staff mentions found in the filtered data")
    
    with col2:
        # Sample reviews preview
        st.subheader("📝 Recent Reviews Sample")
        if not filtered_df.empty:
            sample_reviews = filtered_df[['rating', 'date', 'Review']].head(5)
            for _, review in sample_reviews.iterrows():
                with st.expander(f"⭐ {review['rating']} - {review['date'].strftime('%Y-%m-%d')}"):
                    st.write(review['Review'][:200] + "..." if len(review['Review']) > 200 else review['Review'])
        else:
            st.info("No reviews in selected date range")
    
    # Recommendations Section
    st.subheader("🚀 AI-Generated Business Recommendations")
    
    recommendations = filtered_analyzer.generate_recommendations()
    
    for category, items in recommendations.items():
        with st.expander(f"{category}"):
            for item in items:
                st.write(f"• {item}")
    
    # Data Summary
    st.sidebar.markdown("---")
    st.sidebar.subheader("Data Summary")
    st.sidebar.write(f"Total Reviews: {len(df)}")
    st.sidebar.write(f"Date Range: {df['date'].min().strftime('%Y-%m-%d')} to {df['date'].max().strftime('%Y-%m-%d')}")
    st.sidebar.write(f"Filtered Reviews: {len(filtered_df)}")
    
    # Export Options
    st.sidebar.markdown("---")
    st.sidebar.subheader("Export Data")
    
    if st.sidebar.button("📊 Generate Analysis Report"):
        # Generate summary statistics
        sentiment_stats = filtered_analyzer.get_sentiment_stats()
        topic_stats = filtered_analyzer.get_topic_analysis()
        
        report = f"""
McDonald's Madurai Customer Feedback Analysis Report
Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Period: {start_date} to {end_date}

SUMMARY STATISTICS:
==================
Total Reviews: {len(filtered_df)}
Average Rating: {filtered_df['rating'].mean():.2f}
Positive Sentiment: {sentiment_stats.get('Positive', 0)}
Neutral Sentiment: {sentiment_stats.get('Neutral', 0)}
Negative Sentiment: {sentiment_stats.get('Negative', 0)}

TOP TOPICS MENTIONED:
====================
"""
        for topic, count in topic_stats.most_common():
            report += f"{topic}: {count} mentions\n"
        
        report += "\nRECOMMENDATIONS:\n===============\n"
        for category, items in recommendations.items():
            report += f"\n{category}:\n"
            for item in items:
                report += f"- {item}\n"
        
        st.sidebar.download_button(
            label="📥 Download Report",
            data=report,
            file_name=f"mcdonalds_analysis_report_{datetime.now().strftime('%Y%m%d_%H%M')}.txt",
            mime="text/plain"
        )

if __name__ == "__main__":
    main()