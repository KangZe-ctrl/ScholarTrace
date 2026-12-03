"""Small, dependency-free BM25 lexical retrieval with exact source spans."""
from collections import Counter
import math
import re
from .store import Evidence


def tokens(text):
    # English/Unicode words and individual CJK characters; a simple baseline.
    return re.findall(r"[\u3400-\u9fff]|[^\W_\u3400-\u9fff]+", text.casefold())


def spans(text, limit=700):
    """Return bounded chunks; preserve exact character offsets (no normalization)."""
    start = 0
    while start < len(text):
        end = min(start + limit, len(text))
        if end < len(text):
            cut = max(text.rfind("\n", start + limit // 2, end),
                      text.rfind(" ", start + limit // 2, end))
            if cut > start:
                end = cut + 1
        s, t = start, end
        while s < t and text[s].isspace(): s += 1
        while t > s and text[t-1].isspace(): t -= 1
        if s < t:
            yield s, t
        start = end


def retrieve(library, query, top_k=6):
    if not 1 <= top_k <= 50:
        raise ValueError("top_k must be in [1,50]")
    terms = set(tokens(query))
    if not terms:
        return []
    chunks = []
    for page in library.pages():
        for s, e in spans(page["text"]):
            quote = page["text"][s:e]
            counts = Counter(tokens(quote))
            if counts:
                chunks.append((page, s, e, quote, counts))
    if not chunks:
        return []
    n = len(chunks)
    avg = sum(sum(c[4].values()) for c in chunks) / n
    df = {term: sum(term in c[4] for c in chunks) for term in terms}
    ranked = []
    for page, s, e, quote, counts in chunks:
        length = sum(counts.values())
        score = 0.0
        for term in terms:
            f = counts[term]
            if f:
                idf = math.log(1 + (n - df[term] + .5) / (df[term] + .5))
                score += idf * f * 2.5 / (f + 1.5 * (.25 + .75 * length / avg))
        if score > 0:
            ranked.append(Evidence(page["source_id"], page["title"], page["number"], s, e, quote, score))
    return sorted(ranked, key=lambda e: (-e.score, e.id))[:top_k]
