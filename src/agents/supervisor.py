import asyncio
from typing import TypedDict
from langgraph.graph import START, END, StateGraph
from src.agents.researcher import researcher
from src.research import ConductResearch
from src.tools.reflection import reflect


class SupervisorState(TypedDict, total=False):
    brief: str
    topics: list
    notes: list
    evidence: dict
    warnings: list
    round: int
    gap: str


def supervisor(run, multi, library):
    workers = asyncio.Semaphore(2)
    agent = researcher(run, library)

    async def plan(s):
        run.emit("Planning the research")
        topics = [s["brief"]]
        if multi:
            topics = (
                await run.ask(
                    ConductResearch,
                    "Split the brief into two complementary standalone questions. Preserve scope and avoid duplication.",
                    s["brief"],
                )
            ).topics
        return {
            "topics": list(
                {t.strip().casefold(): t for t in topics if t.strip()}.values()
            )
            or [s["brief"]]
        }

    async def worker(topic):
        async with workers:
            run.emit("Investigating " + topic[:100])
            async with asyncio.timeout(165):
                return await agent.ainvoke({"topic": topic})

    async def delegate(s):
        tasks = [s["gap"]] if s.get("gap") else s["topics"]
        results = await asyncio.gather(
            *(worker(t) for t in tasks), return_exceptions=True
        )
        notes = list(s.get("notes", []))
        evidence = dict(s.get("evidence", {}))
        warnings = list(s.get("warnings", []))
        for topic, result in zip(tasks, results):
            if isinstance(result, BaseException):
                warnings.append(
                    f"Missing research on {topic} ({type(result).__name__})"
                )
                continue
            evidence.update(result["evidence"])
            notes.append(result["summary"])
            warnings.extend(result["warnings"])
        gap = ""
        if multi and not s.get("round"):
            run.emit("Checking for gaps")
            try:
                gap = await reflect(run, s["brief"], notes)
            except Exception:
                warnings.append("Supervisor review failed.")
            if gap.casefold() in {t.casefold() for t in tasks}:
                gap = ""
        return dict(
            notes=notes,
            evidence=evidence,
            warnings=warnings,
            round=s.get("round", 0) + 1,
            gap=gap,
        )

    g = StateGraph(SupervisorState)
    g.add_node("plan", plan)
    g.add_node("delegate", delegate)
    g.add_edge(START, "plan")
    g.add_edge("plan", "delegate")
    g.add_conditional_edges("delegate", lambda s: "delegate" if s["gap"] else END)
    return g.compile()
