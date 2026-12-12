import re
from src.research import Report


def plain(value):
    return re.sub(r"[\[\]<>#`!*]|https?://\S+", "", " ".join(value.split()))


async def write(run, state):
    run.emit("Writing and checking citations")
    sources = list(state["evidence"])
    if not sources:
        raise RuntimeError("No usable sources")
    data = [
        state.get("conversation", [])[-1:],
        state["brief"],
        state["notes"],
        dict(enumerate(state["evidence"].values(), 1)),
    ]
    report = await run.ask(
        Report,
        "Write a concise answer. Open with the answer, then explain why it matters in concrete terms. Use only numbered extracts for factual claims. Give each claim supporting source numbers in sources. No links, citation markers or Markdown in the text. Identify real limitations or leave that field empty.",
        data,
    )
    lines = ["# " + plain(report.title)]
    used = []
    for claim in report.claims:
        if any(n < 1 or n > len(sources) for n in claim.sources):
            state["warnings"].append("Omitted a claim with an invalid reference.")
            continue
        refs = []
        for n in dict.fromkeys(claim.sources):
            url = sources[n - 1]
            if url not in used:
                used.append(url)
            refs.append(f"[{used.index(url) + 1}]")
        lines.append(plain(claim.text) + " " + " ".join(refs))
    if not used:
        raise RuntimeError("No valid citations")
    if report.limitations:
        lines.append("## Limits\n\n" + plain(report.limitations))
    lines.append("## Sources")
    lines.extend(
        f"[{n}] <{url}>" if url != "local:guide" else f"[{n}] Local research guide"
        for n, url in enumerate(used, 1)
    )
    return {
        "report": "\n\n".join(lines),
        "sources": used,
        "warnings": state["warnings"],
    }
