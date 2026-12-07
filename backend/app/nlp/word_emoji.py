import base64
from collections import Counter, defaultdict
from io import BytesIO
import re
from typing import Any, Dict, Iterable, List, Optional, Set

from wordcloud import WordCloud

from app.analytics.emoji_utils import extract_emojis


_FALLBACK_STOPWORDS: Set[str] = {
    "a", "about", "above", "after", "again", "against", "all", "am", "an", "and",
    "any", "are", "aren't", "as", "at", "be", "because", "been", "before", "being",
    "below", "between", "both", "but", "by", "can", "can't", "cannot", "could",
    "couldn't", "did", "didn't", "do", "does", "doesn't", "doing", "don't", "down",
    "during", "each", "few", "for", "from", "further", "had", "hadn't", "has",
    "hasn't", "have", "haven't", "having", "he", "he'd", "he'll", "he's", "her",
    "here", "here's", "hers", "herself", "him", "himself", "his", "how", "how's",
    "i", "i'd", "i'll", "i'm", "i've", "if", "in", "into", "is", "isn't", "it",
    "it's", "its", "itself", "just", "let's", "me", "more", "most", "mustn't", "my",
    "myself", "no", "nor", "not", "of", "off", "on", "once", "only", "or", "other",
    "ought", "our", "ours", "ourselves", "out", "over", "own", "same", "shan't",
    "she", "she'd", "she'll", "she's", "should", "shouldn't", "so", "some", "such",
    "than", "that", "that's", "the", "their", "theirs", "them", "themselves",
    "then", "there", "there's", "these", "they", "they'd", "they'll", "they're",
    "they've", "this", "those", "through", "to", "too", "under", "until", "up",
    "very", "was", "wasn't", "we", "we'd", "we'll", "we're", "we've", "were",
    "weren't", "what", "what's", "when", "when's", "where", "where's", "which",
    "while", "who", "who's", "whom", "why", "why's", "with", "won't", "would",
    "wouldn't", "you", "you'd", "you'll", "you're", "you've", "your", "yours",
    "yourself", "yourselves", "im", "dont", "cant", "wont", "ok", "okay", "yeah",
    "yes", "oh", "um", "uh", "got", "get", "will", "like", "also", "one", "now",
}

_TOKEN_RE = re.compile(r"[^\W\d_]+(?:'[^\W\d_]+)?", re.UNICODE)
_URL_RE = re.compile(r"https?://\S+", re.IGNORECASE)


def get_stopwords(custom_stopwords: Optional[Iterable[str]] = None) -> Set[str]:
    """Load NLTK English stopwords when locally available, merged with fallback & custom words."""
    words = set(_FALLBACK_STOPWORDS)
    try:
        from nltk.corpus import stopwords as nltk_stopwords

        words.update(w.lower() for w in nltk_stopwords.words("english"))
    except LookupError:
        pass

    if custom_stopwords:
        for w in custom_stopwords:
            cleaned = w.strip().lower()
            if cleaned:
                words.add(cleaned)
    return words


def _tokenize_clean(text: str, stopword_set: Set[str]) -> List[str]:
    no_urls = _URL_RE.sub(" ", text.lower())
    return [
        tok for tok in _TOKEN_RE.findall(no_urls)
        if len(tok) > 1 and tok not in stopword_set
    ]


def _render_wordcloud_base64(frequencies: Dict[str, int]) -> Optional[str]:
    """Render a dark-themed WordCloud PNG encoded as a data URL."""
    if not frequencies:
        return None
    wc = WordCloud(
        width=760,
        height=380,
        background_color="#080D1B",
        colormap="cool",
        max_words=80,
        prefer_horizontal=0.85,
        collocations=False,
    ).generate_from_frequencies(frequencies)

    img = wc.to_image()
    buf = BytesIO()
    img.save(buf, format="PNG")
    encoded = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


def compute_word_and_emoji_analysis(
    messages: List[Dict[str, Any]],
    custom_stopwords: Optional[List[str]] = None,
    include_wordcloud_images: bool = True,
) -> Dict[str, Any]:
    """Analyze frequent words, phrases, questions, repeated expressions, word clouds, and emojis."""
    stopword_set = get_stopwords(custom_stopwords)

    word_counts: Counter[str] = Counter()
    participant_word_counts: Dict[str, Counter[str]] = defaultdict(Counter)
    phrase_counts: Counter[str] = Counter()
    question_counts: Counter[str] = Counter()

    emoji_counts: Counter[str] = Counter()
    participant_emoji_counts: Dict[str, Counter[str]] = defaultdict(Counter)

    for m in messages:
        if m.get("is_system_message") or m.get("message_type") != "text":
            continue
        content = str(m.get("message", "")).strip()
        if not content:
            continue

        sender = m.get("participant")

        for em in extract_emojis(content):
            emoji_counts[em] += 1
            if sender:
                participant_emoji_counts[str(sender)][em] += 1

        if "?" in content:
            normalized_q = re.sub(r"\s+", " ", content).strip()
            if len(normalized_q) <= 180:
                question_counts[normalized_q] += 1

        tokens = _tokenize_clean(content, stopword_set)
        for tok in tokens:
            word_counts[tok] += 1
            if sender:
                participant_word_counts[str(sender)][tok] += 1

        # 2-grams and 3-grams from meaningful tokens
        for n in (2, 3):
            for idx in range(len(tokens) - n + 1):
                ngram = " ".join(tokens[idx : idx + n])
                phrase_counts[ngram] += 1

    top_words = [{"word": w, "count": c} for w, c in word_counts.most_common(30)]
    top_phrases = [{"phrase": p, "count": c} for p, c in phrase_counts.most_common(20)]
    repeated_expressions = [
        {"expression": p, "count": c}
        for p, c in phrase_counts.most_common(25)
        if c >= 2
    ][:15]
    common_questions = [
        {"question": q, "count": c}
        for q, c in question_counts.most_common(10)
    ]

    overall_cloud_b64 = (
        _render_wordcloud_base64(dict(word_counts.most_common(120)))
        if include_wordcloud_images
        else None
    )

    participant_clouds: Dict[str, Optional[str]] = {}
    if include_wordcloud_images:
        for participant, counts in sorted(
            participant_word_counts.items(),
            key=lambda item: sum(item[1].values()),
            reverse=True,
        )[:6]:
            participant_clouds[participant] = _render_wordcloud_base64(
                dict(counts.most_common(100))
            )

    participant_emoji_comparison = []
    for participant, counts in sorted(
        participant_emoji_counts.items(),
        key=lambda item: sum(item[1].values()),
        reverse=True,
    ):
        participant_emoji_comparison.append(
            {
                "participant": participant,
                "total_emojis": sum(counts.values()),
                "unique_emojis": len(counts),
                "top_emojis": [
                    {"emoji": e, "count": c} for e, c in counts.most_common(8)
                ],
            }
        )

    words_payload = {
        "total_meaningful_words": sum(word_counts.values()),
        "unique_meaningful_words": len(word_counts),
        "custom_stopwords_applied": sorted({w.strip().lower() for w in (custom_stopwords or []) if w.strip()}),
        "top_words": top_words,
        "top_phrases": top_phrases,
        "repeated_expressions": repeated_expressions,
        "common_questions": common_questions,
        "word_cloud_image": overall_cloud_b64,
        "participant_word_clouds": participant_clouds,
    }

    emojis_payload = {
        "total_emojis": sum(emoji_counts.values()),
        "unique_emojis": len(emoji_counts),
        "top_emojis": [{"emoji": e, "count": c} for e, c in emoji_counts.most_common(20)],
        "by_participant": participant_emoji_comparison,
    }

    return {
        "words": words_payload,
        "emojis": emojis_payload,
    }
