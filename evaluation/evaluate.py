import asyncio, json, sys, re, time
from pathlib import Path
from pydantic import BaseModel, Field
from src.research import Run
from src.workflow import research


class Review(BaseModel):
    factual_accuracy: float = Field(ge=0, le=1)
    citation_support: float = Field(ge=0, le=1)
    completeness: float = Field(ge=0, le=1)
    relevance: float = Field(ge=0, le=1)
    rationale: str


async def evaluate(case, multi):
    run = Run(lambda e: print(e, flush=True))
    result = await research(run, [{"user": case["question"]}], multi)
    seconds = round(time.monotonic() - run.started, 2)
    tokens = run.tokens
    report = result["report"]
    paragraphs = [
        p
        for p in report.split("## Sources")[0].split("\n\n")
        if p and not p.startswith("#")
    ]
    coverage = sum(bool(re.search(r"\[\d+\]", p)) for p in paragraphs) / max(
        1, len(paragraphs)
    )
    evidence = [result["evidence"][url] for url in result["sources"]]
    review = await run.ask(
        Review,
        "Score 0 to 1. Check claims for factual accuracy against the extracts, citation support against corresponding 1-based extract IDs, completeness against question and expected concepts, and source relevance. Explain errors.",
        [case, report, evidence],
    )
    return dict(
        multi=multi,
        seconds=seconds,
        tokens=tokens,
        coverage=coverage,
        report=report,
        **review.model_dump(),
    )


async def main(limit):
    cases = json.loads(Path(__file__).with_name("dataset.json").read_text())
    Path("artifacts").mkdir(exist_ok=True)
    for case in cases[:limit]:
        for multi in (False, True):
            try:
                row = await evaluate(case, multi)
            except Exception as e:
                row = {"multi": multi, "error": type(e).__name__}
            print(row, flush=True)
            with open("artifacts/evaluation.jsonl", "a", encoding="utf8") as out:
                print(json.dumps({**case, **row}), file=out)


if __name__ == "__main__":
    asyncio.run(main(int(sys.argv[1]) if len(sys.argv) > 1 else 20))
