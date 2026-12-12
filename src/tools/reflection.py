from src.research import ResearchComplete


async def reflect(run, topic, evidence):
    review = await run.ask(
        ResearchComplete,
        "Check the evidence against the question. Return one targeted follow-up search only for a material gap. Otherwise return an empty gap.",
        [topic, evidence],
    )
    return review.gap.strip()
