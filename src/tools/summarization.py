import re


def summarize(text, query):
    terms = set(re.findall(r"\w{4,}", query.lower()))
    sentences = re.split(r"(?<=[.!?])\s+", " ".join(text.split()))
    ranked = sorted(
        enumerate(sentences),
        key=lambda pair: -len(terms.intersection(re.findall(r"\w+", pair[1].lower()))),
    )
    return " ".join(s for _, s in sorted(ranked[:4]))[:950]
