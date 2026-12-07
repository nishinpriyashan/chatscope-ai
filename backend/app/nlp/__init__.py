"""NLP sentiment, emotion, word/emoji, topic, and AI insights modules (Phase 4)."""

from app.nlp.emotion import classify_message_emotion, compute_emotion_analysis
from app.nlp.insights import compute_conversation_insights, extract_tfidf_topics
from app.nlp.sentiment import (
    compute_sentiment_analysis,
    is_multilingual_transformer_available,
    score_message_sentiment,
)
from app.nlp.word_emoji import compute_word_and_emoji_analysis, get_stopwords

__all__ = [
    "score_message_sentiment",
    "compute_sentiment_analysis",
    "is_multilingual_transformer_available",
    "classify_message_emotion",
    "compute_emotion_analysis",
    "compute_word_and_emoji_analysis",
    "get_stopwords",
    "extract_tfidf_topics",
    "compute_conversation_insights",
]
