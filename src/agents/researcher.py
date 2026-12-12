from typing import TypedDict
from langgraph.graph import START, END, StateGraph
from src.research import Decision, Findings
from src.tools.web_search import search
from src.tools.mcp_client import local
from src.tools.reflection import reflect


class ResearcherState(TypedDict, total=False):
    topic: str
    evidence: dict
    steps: list
    decision: Decision
    gap: str
    summary: str
    warnings: list


def researcher(run, library=False):
    async def decide(s):
        if library and not s.get("steps"):
            return {"decision": Decision(action="guide", query=s["topic"])}
        actions = "web, finish"
        if library:
            actions += ", guide (read local project guide), lookup (search that guide)"
        decision = await run.ask(
            Decision,
            f"Choose an action from {actions}. Search first. Prefer primary sources. Use local tools only for the local project. Focus the query on the remaining gap. Finish if covered.",
            [s["topic"], s.get("steps", []), s.get("gap", "")],
        )
        if decision.action == "finish" and not s.get("evidence"):
            decision = Decision(action="web", query=s["topic"])
        return {"decision": decision}

    async def execute(s):
        d = s["decision"]
        query = d.query.strip() or s["topic"]
        run.emit("Researching via " + d.action[:20])
        warnings = list(s.get("warnings", []))
        try:
            if d.action in ("web", "search", "web_search"):
                rows = await search(query)
            elif library and d.action in ("guide", "lookup"):
                rows = await local(d.action, query)
            else:
                raise ValueError("Unknown tool")
        except Exception as e:
            rows = {}
            warnings.append("A tool failed (" + type(e).__name__ + ").")
        evidence = {**s.get("evidence", {}), **rows}
        steps = [*s.get("steps", []), (d.action, query, len(rows))]
        gap = ""
        if len(steps) < 2:
            try:
                gap = (
                    await reflect(run, s["topic"], evidence) if evidence else s["topic"]
                )
            except Exception:
                warnings.append("Evidence review failed.")
        return dict(steps=steps, evidence=evidence, gap=gap, warnings=warnings)

    async def compress(s):
        if not s.get("evidence"):
            raise ValueError("No evidence")
        try:
            result = await run.ask(
                Findings,
                "Summarize relevant findings in three sentences. Flag conflicts and missing evidence.",
                [s["topic"], s["evidence"]],
            )
            return result.model_dump()
        except Exception:
            return dict(
                summary="Review source extracts directly.",
                warnings=s["warnings"] + ["Compression failed."],
            )

    g = StateGraph(ResearcherState)
    for node in (decide, execute, compress):
        g.add_node(node.__name__, node)
    g.add_edge(START, "decide")
    g.add_conditional_edges(
        "decide",
        lambda s: "compress" if s["decision"].action == "finish" else "execute",
    )
    g.add_conditional_edges("execute", lambda s: "decide" if s["gap"] else "compress")
    g.add_edge("compress", END)
    return g.compile()
