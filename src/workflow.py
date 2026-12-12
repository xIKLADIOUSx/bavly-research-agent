from langgraph.graph import START, END, StateGraph
from src.agents.scoping import Scope, scoping
from src.agents.supervisor import SupervisorState, supervisor
from src.agents.report_writer import write


class Application(Scope, SupervisorState, total=False):
    report: str
    sources: list


async def research(run, conversation, multi=True, library=False):
    async def report(s):
        return await write(run, s)

    g = StateGraph(Application)
    g.add_node("scope", scoping(run, library))
    g.add_node("supervise", supervisor(run, multi, library))
    g.add_node("write", report)
    g.add_edge(START, "scope")
    g.add_conditional_edges("scope", lambda s: END if s["question"] else "supervise")
    g.add_edge("supervise", "write")
    g.add_edge("write", END)
    result = await g.compile().ainvoke({"conversation": conversation})
    run.emit("Waiting for details" if result["question"] else "Complete")
    return result
