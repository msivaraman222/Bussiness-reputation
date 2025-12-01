# app.py
"""
Streamlit dashboard: McDonald's Feedback Analytics (full, ready-to-run)
Features:
- Load google_reviews_processed.csv (or upload via UI)
- Timezone-safe date handling
- Sentiment, topic, staff analysis
- Charts with data labels (pie, bars, line, histogram)
- KPIs, recommendations, report download

Run:
    streamlit run app.py
"""

import os
import json
import re
import warnings
from collections import Counter
from datetime import datetime

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

warnings.filterwarnings("ignore")

st.set_page_config(page_title="McDonald's Feedback Analytics", page_icon="🍔", layout="wide")


class ReviewAnalyzer:
    def __init__(self, df: pd.DataFrame):
        self.df = df.copy()
        # Ensure date column is datetime (naive)
        if 'date' in self.df.columns:
            self.df['date'] = pd.to_datetime(self.df['date'], errors='coerce')
        # Drop invalid dates
        if 'date' in self.df.columns:
            self.df = self.df.dropna(subset=['date'])
        self.df['month'] = self.df['date'].dt.to_period('M').astype(str) if 'date' in self.df.columns else None

    def categorize_sentiment(self, rating):
        try:
            rating = float(rating)
            if rating >= 4.5:
                return 'Positive'
            elif rating >= 3:
                return 'Neutral'
            else:
                return 'Negative'
        except Exception:
            return 'Neutral'

    def extract_topics(self, text):
        topics = []
        if pd.isna(text):
            return topics

        text_lower = str(text).lower()

        def add_if_contains(keywords, label):
            for k in keywords:
                if k in text_lower:
                    if label not in topics:
                        topics.append(label)
                    return

        add_if_contains(['service', 'staff', 'wait', 'order', 'queue', 'billing', 'management', 'counter'], 'service')
        add_if_contains(['burger', 'chicken', 'fries', 'taste', 'food', 'quality', 'fresh', 'stale', 'meal', 'delicious'], 'food_quality')
        add_if_contains(['ambience', 'atmosphere', 'clean', 'space', 'floor', 'ac', 'cooling', 'place', 'environment'], 'ambience')
        add_if_contains(['durga', 'sowmiya', 'akalya', 'eswari', 'prince', 'chandru', 'venkatesh', 'kaviyan', 'employee', 'worker', 'attendant'], 'staff')
        add_if_contains(['price', 'cost', 'money', 'expensive', 'affordable', 'worth', 'value'], 'pricing')
        add_if_contains(['hygiene', 'mosquito', 'fly', 'smell', 'poisoning', 'dirty', 'untidy'], 'hygiene')
        add_if_contains(['wait', 'delay', 'slow', 'quick', 'fast', 'minute', 'hour', 'time'], 'wait_time')

        return topics

    def get_sentiment_stats(self):
        if 'rating' not in self.df.columns:
            return pd.Series(dtype=int)
        self.df['sentiment'] = self.df['rating'].apply(self.categorize_sentiment)
        sentiment_counts = self.df['sentiment'].value_counts().reindex(['Positive', 'Neutral', 'Negative'], fill_value=0)
        return sentiment_counts

    def get_topic_analysis(self):
        if 'Review' not in self.df.columns:
            return Counter()
        self.df['topics'] = self.df['Review'].apply(self.extract_topics)
        all_topics = [t for topics in self.df['topics'] for t in topics]
        return Counter(all_topics)

    def get_staff_mentions(self):
        staff_mentions = {}
        staff_names = ['durga', 'sowmiya', 'akalya', 'eswari', 'prince', 'chandru', 'venkatesh', 'kaviyan']
        if 'Review' not in self.df.columns:
            return staff_mentions

        reviews_lower = self.df['Review'].astype(str).str.lower()
        for staff in staff_names:
            count = int(reviews_lower.str.contains(re.escape(staff), na=False).sum())
            if count > 0:
                staff_mentions[staff.title()] = count
        return staff_mentions

    def generate_recommendations(self):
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

        if topic_counts.get('food_quality', 0) > 10:
            recommendations["🚀 Immediate Actions (1-2 weeks)"].append("Urgent review of chicken supply chain and cooking processes")
        if topic_counts.get('service', 0) > 15:
            recommendations["🚀 Immediate Actions (1-2 weeks)"].append("Immediate customer service training for all front-line staff")
        if topic_counts.get('hygiene', 0) > 5:
            recommendations["🚀 Immediate Actions (1-2 weeks)"].append("Deep cleaning schedule and hygiene audit")

        return recommendations


# Chart functions with data labels
def create_sentiment_chart(analyzer: ReviewAnalyzer):
    sentiment_counts = analyzer.get_sentiment_stats()
    df_pie = sentiment_counts.reset_index()
    df_pie.columns = ['sentiment', 'count']
    if df_pie['count'].sum() == 0:
        fig = go.Figure()
        fig.add_annotation(text="No sentiment data", x=0.5, y=0.5, showarrow=False)
        fig.update_layout(title="Sentiment Distribution")
        return fig

    fig = px.pie(df_pie, names='sentiment', values='count', title="Sentiment Distribution",
                 color='sentiment',
                 color_discrete_map={'Positive': '#2E8B57', 'Neutral': '#FFD700', 'Negative': '#DC143C'})
    fig.update_traces(textposition='inside', textinfo='percent+label')
    return fig


def create_topic_chart(analyzer: ReviewAnalyzer):
    topic_counts = analyzer.get_topic_analysis()
    if not topic_counts:
        fig = go.Figure()
        fig.add_annotation(text="No topics found in current filter", x=0.5, y=0.5, showarrow=False)
        fig.update_layout(title="Topic Frequency Analysis")
        return fig

    df_topics = pd.DataFrame(topic_counts.items(), columns=['topic', 'count']).sort_values('count', ascending=False)
    fig = px.bar(df_topics, x='topic', y='count', title="Topic Frequency Analysis",
                 labels={'topic': 'Topics', 'count': 'Frequency'},
                 color='count', color_continuous_scale='Viridis', text='count')
    fig.update_traces(textposition='outside')
    fig.update_layout(xaxis_tickangle=-45)
    return fig


def create_trend_chart(df: pd.DataFrame):
    if df is None or df.empty:
        fig = go.Figure()
        fig.add_annotation(text="No Data Available for Selected Period", x=0.5, y=0.5, showarrow=False)
        fig.update_layout(title="Weekly Rating Trends")
        return fig

    temp = df.copy()
    temp['date'] = pd.to_datetime(temp['date'])
    temp['week'] = temp['date'].dt.isocalendar().week
    temp['year'] = temp['date'].dt.year
    temp['year_week'] = temp['year'].astype(str) + '-W' + temp['week'].astype(str).str.zfill(2)
    weekly_avg = temp.groupby('year_week')['rating'].mean().reset_index()

    if weekly_avg.empty:
        fig = go.Figure()
        fig.add_annotation(text="Not enough data to plot trends", x=0.5, y=0.5, showarrow=False)
        fig.update_layout(title="Weekly Rating Trends")
        return fig

    # round ratings for label clarity
    weekly_avg['rating_label'] = weekly_avg['rating'].round(2).astype(str)
    fig = px.line(weekly_avg, x='year_week', y='rating', title="Weekly Rating Trends", markers=True, text='rating_label')
    fig.update_traces(textposition='top center')
    fig.update_layout(xaxis_tickangle=-45)
    return fig


def create_staff_chart(analyzer: ReviewAnalyzer):
    staff_mentions = analyzer.get_staff_mentions()
    if not staff_mentions:
        fig = go.Figure()
        fig.add_annotation(text="No staff mentions", x=0.5, y=0.5, showarrow=False)
        fig.update_layout(title="Staff Recognition Frequency")
        return fig

    df_staff = pd.DataFrame(list(staff_mentions.items()), columns=['staff', 'mentions']).sort_values('mentions', ascending=False)
    fig = px.bar(df_staff, x='staff', y='mentions', title="Staff Recognition Frequency",
                 labels={'staff': 'Staff Members', 'mentions': 'Number of Mentions'},
                 color='mentions', color_continuous_scale='Blues', text='mentions')
    fig.update_traces(textposition='outside')
    return fig


def create_rating_distribution(df: pd.DataFrame):
    if df is None or df.empty:
        fig = go.Figure()
        fig.add_annotation(text="No Data Available", x=0.5, y=0.5, showarrow=False)
        fig.update_layout(title="Rating Distribution")
        return fig

    df_copy = df.copy()
    df_copy['rating'] = pd.to_numeric(df_copy['rating'], errors='coerce')
    df_copy = df_copy.dropna(subset=['rating'])
    # add binned labels later if needed
    fig = px.histogram(df_copy, x='rating', title="Rating Distribution", nbins=5, text_auto=True)
    fig.update_layout(xaxis_title="Rating", yaxis_title="Count")
    return fig


# Data loading & timezone normalization
@st.cache_data
def load_data():
    local_path = 'google_reviews_processed.csv'
    if os.path.exists(local_path):
        try:
            df = pd.read_csv(local_path)
        except Exception as e:
            st.error(f"Error reading {local_path}: {e}")
            return pd.DataFrame()
    else:
        st.info("Upload your CSV (expected columns: rating, date, Review) or place 'google_reviews_processed.csv' next to this script.")
        uploaded = st.file_uploader("Upload CSV", type=['csv'])
        if uploaded is None:
            return pd.DataFrame()
        try:
            df = pd.read_csv(uploaded)
        except Exception as e:
            st.error(f"Error reading uploaded CSV: {e}")
            return pd.DataFrame()

    required_columns = ['rating', 'date', 'Review']
    if not all(col in df.columns for col in required_columns):
        st.error(f"CSV file must contain columns: {required_columns}")
        return pd.DataFrame()

    # Clean
    df['rating'] = pd.to_numeric(df['rating'], errors='coerce')
    # Parse date, attempt to keep timezone if present but then normalize
    df['date'] = pd.to_datetime(df['date'], errors='coerce', utc=False)
    df = df.dropna(subset=['rating', 'date', 'Review'])

    # Normalize timezone: if tz-aware convert to naive (drop tz)
    try:
        if pd.api.types.is_datetime64tz_dtype(df['date'].dtype):
            df['date'] = df['date'].dt.tz_convert(None)
        else:
            # ensure dtype is datetime64[ns] without tz
            df['date'] = pd.to_datetime(df['date'], errors='coerce')
            # If still tz-aware in some pandas, remove
            if pd.api.types.is_datetime64tz_dtype(df['date'].dtype):
                df['date'] = df['date'].dt.tz_convert(None)
    except Exception:
        # fallback: coerce to naive datetime
        df['date'] = pd.to_datetime(df['date'].astype(str), errors='coerce')
    df = df.dropna(subset=['date'])
    return df.reset_index(drop=True)


def main():
    st.title("🍔 McDonald's Madurai - Customer Feedback Analytics Dashboard")

    df = load_data()
    if df.empty:
        st.warning("No data loaded. Please check your CSV file or upload one.")
        return

    # Ensure date dtype is naive datetime so filtering works
    try:
        if pd.api.types.is_datetime64tz_dtype(df['date'].dtype):
            df['date'] = df['date'].dt.tz_convert(None)
    except Exception:
        df['date'] = pd.to_datetime(df['date'].astype(str), errors='coerce')

    analyzer = ReviewAnalyzer(df)

    # Sidebar filters
    st.sidebar.title("Dashboard Controls")
    st.sidebar.markdown("### Filter Options")

    min_date = df['date'].min().date()
    max_date = df['date'].max().date()

    col1, col2 = st.sidebar.columns(2)
    with col1:
        start_date = st.date_input("Start Date", min_date, min_value=min_date, max_value=max_date)
    with col2:
        end_date = st.date_input("End Date", max_date, min_value=min_date, max_value=max_date)

    # Convert to datetime and include end day full range
    start_dt = pd.to_datetime(start_date)
    end_dt = pd.to_datetime(end_date) + pd.Timedelta(hours=23, minutes=59, seconds=59)

    # Filter DataFrame
    mask = (df['date'] >= start_dt) & (df['date'] <= end_dt)
    filtered_df = df.loc[mask].reset_index(drop=True)
    filtered_analyzer = ReviewAnalyzer(filtered_df)

    # KPIs
    st.subheader("📊 Key Performance Indicators")
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        avg_rating = filtered_df['rating'].mean() if not filtered_df.empty else np.nan
        avg_display = f"{avg_rating:.2f} ⭐" if not np.isnan(avg_rating) else "N/A"
        st.metric("Average Rating", avg_display)

    with col2:
        total_reviews = len(filtered_df)
        st.metric("Total Reviews", total_reviews)

    with col3:
        positive_reviews = int((filtered_df['rating'] >= 4).sum()) if not filtered_df.empty else 0
        positive_pct = (positive_reviews / total_reviews * 100) if total_reviews > 0 else 0.0
        st.metric("Positive Reviews (4-5⭐)", positive_reviews, f"{positive_pct:.1f}%")

    with col4:
        negative_reviews = int((filtered_df['rating'] <= 2).sum()) if not filtered_df.empty else 0
        negative_pct = (negative_reviews / total_reviews * 100) if total_reviews > 0 else 0.0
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
        st.plotly_chart(staff_fig, use_container_width=True)
    with col2:
        st.subheader("📝 Recent Reviews Sample")
        if not filtered_df.empty:
            sample_reviews = filtered_df[['rating', 'date', 'Review']].sort_values('date', ascending=False).head(5)
            for _, review in sample_reviews.iterrows():
                with st.expander(f"⭐ {review['rating']} - {pd.to_datetime(review['date']).strftime('%Y-%m-%d')}"):
                    txt = str(review['Review'])
                    st.write(txt if len(txt) <= 1000 else txt[:1000] + "...")
        else:
            st.info("No reviews in selected date range")

    # Recommendations
    st.subheader("🚀 AI-Generated Business Recommendations")
    recommendations = filtered_analyzer.generate_recommendations()
    for category, items in recommendations.items():
        with st.expander(f"{category}"):
            for item in items:
                st.write(f"• {item}")

    # Sidebar summary + export
    st.sidebar.markdown("---")
    st.sidebar.subheader("Data Summary")
    st.sidebar.write(f"Total Reviews: {len(df)}")
    try:
        st.sidebar.write(f"Date Range: {df['date'].min().strftime('%Y-%m-%d')} to {df['date'].max().strftime('%Y-%m-%d')}")
    except Exception:
        st.sidebar.write("Date Range: N/A")
    st.sidebar.write(f"Filtered Reviews: {len(filtered_df)}")

    st.sidebar.markdown("---")
    st.sidebar.subheader("Export Data")
    if st.sidebar.button("📊 Generate Analysis Report"):
        sentiment_stats = filtered_analyzer.get_sentiment_stats()
        topic_stats = filtered_analyzer.get_topic_analysis()

        avg_rating_val = filtered_df['rating'].mean() if not filtered_df.empty else np.nan
        avg_rating_str = f"{avg_rating_val:.2f}" if not np.isnan(avg_rating_val) else "N/A"

        report = f"""
McDonald's Madurai Customer Feedback Analysis Report
Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Period: {start_date} to {end_date}

SUMMARY STATISTICS:
==================
Total Reviews: {len(filtered_df)}
Average Rating: {avg_rating_str}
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
