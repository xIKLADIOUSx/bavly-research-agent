"""Run with: uv run python -m examples.phase2 --mode all"""

import argparse
import asyncio
from pathlib import Path
from uuid import uuid4

from langchain_core.messages import HumanMessage

from src.LLM import get_llm
from src.graph import build_graph
from src.schemas import LearningSummary


def config(thread_id: str) -> dict:
    return {"configurable": {"thread_id": thread_id}, "recursion_limit": 12}


def show(messages):
    for message in messages:
        print(f"{type(message).__name__}: {message.content}")
        if getattr(message, "tool_calls", None):
            print(f"  tool_calls={message.tool_calls}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=["invoke", "ainvoke", "stream", "structured", "graph", "all"], default="all")
    parser.add_argument("--prompt", default="Use the tool to multiply 17 by 23.")
    parser.add_argument("--follow-up", default="Add 10 to that result using the tool.")
    args = parser.parse_args()

    # Graph visualization needs no credentials or external rendering service.
    if args.mode == "graph":
        from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel

        class DiagramModel(FakeMessagesListChatModel):
            def bind_tools(self, tools, **kwargs):
                return self

        graph = build_graph(DiagramModel(responses=[]))
    else:
        model = get_llm()
        graph = build_graph(model)

    if args.mode in ("graph", "all"):
        path = Path("artifacts/phase2-graph.md")
        path.parent.mkdir(exist_ok=True)
        path.write_text("```mermaid\n" + graph.get_graph().draw_mermaid() + "\n```\n", encoding="utf-8")
        print(f"Graph written to {path}")

    if args.mode in ("invoke", "all"):
        thread = config(str(uuid4()))
        print("\n--- invoke: complete result ---")
        result = graph.invoke({"messages": [HumanMessage(content=args.prompt)]}, thread)
        show(result["messages"])
        print("\n--- checkpoint: continue the same thread ---")
        result = graph.invoke({"messages": [HumanMessage(content=args.follow_up)]}, thread)
        show(result["messages"][-4:])
        print(f"Saved messages in this thread: {len(graph.get_state(thread).values['messages'])}")

    if args.mode in ("ainvoke", "all"):
        print("\n--- ainvoke: await a complete result ---")

        async def run():
            return await graph.ainvoke(
                {"messages": [HumanMessage(content=args.prompt)]}, config(str(uuid4()))
            )

        show(asyncio.run(run())["messages"])

    if args.mode in ("stream", "all"):
        print("\n--- stream: node updates as they finish ---")
        for update in graph.stream(
            {"messages": [HumanMessage(content=args.prompt)]},
            config(str(uuid4())), stream_mode="updates",
        ):
            for node, values in update.items():
                print(f"Node: {node}")
                show(values["messages"])

    if args.mode in ("structured", "all"):
        print("\n--- structured: Pydantic output via function calling ---")
        structured_model = model.with_structured_output(LearningSummary, method="function_calling")
        summary = structured_model.invoke("Explain LangGraph state reducers in a short learning summary.")
        print(summary.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
