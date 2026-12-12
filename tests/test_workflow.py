import asyncio
from fastapi.testclient import TestClient
from app import api
from src.workflow import research
from src.research import (
    ClarifyWithUser,
    ResearchQuestion,
    ConductResearch,
    ResearchComplete,
    Decision,
    Findings,
    Report,
)


class Fake:
    def __init__(self, progress=lambda e: None):
        self.emit = lambda stage: progress({"stage": stage})

    async def ask(self, schema, instruction, data):
        if schema == ClarifyWithUser:
            ambiguous = len(data) == 1 and data[0]["user"] == "Compare"
            return schema(need_clarification=ambiguous, question="Compare what?")
        if schema == ResearchQuestion:
            return schema(brief=data[-1]["user"])
        if schema == ConductResearch:
            return schema(topics=["water", "Water", "ice"])
        if schema == Decision:
            return schema(action="web", query=data[0])
        if schema == ResearchComplete:
            return schema(gap="")
        if schema == Findings:
            return schema(summary="Ice floats")
        if schema == Report:
            return schema(
                title="Ice",
                claims=[
                    dict(text="Ice floats", sources=[1]),
                    dict(text="Unsupported", sources=[99]),
                ],
                limitations="",
            )
        raise AssertionError(schema)


def test_parallel_partial_failure(monkeypatch):
    seen = []

    async def search(query):
        seen.append(query)
        await asyncio.sleep(0.01)
        if query == "ice":
            raise TimeoutError
        return {"https://example.org": "Ice floats"}

    monkeypatch.setattr("src.agents.researcher.search", search)
    result = asyncio.run(research(Fake(), [{"user": "water vs ice"}]))
    assert [topic.casefold() for topic in seen].count("water") == 1
    assert "Unsupported" not in result["report"]
    assert "Missing research" in result["warnings"][0]
    assert result["sources"] == ["https://example.org"]


def test_persistent_jobs(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "db", tmp_path / "test.db")
    monkeypatch.setattr(api, "Run", Fake)

    async def search(query):
        return {"https://example.org": "Ice floats"}

    monkeypatch.setattr("src.agents.researcher.search", search)
    with TestClient(api.app) as client:
        assert client.post("/jobs", json={"prompt": " "}).status_code == 422
        first = client.post("/jobs", json={"prompt": "Compare"}).json()
        assert "clarify" in client.get("/jobs/" + first["id"] + "/events").text
    with TestClient(api.app) as client:
        second = client.post(
            "/jobs", json={"prompt": "water and ice", "thread": first["thread"]}
        ).json()
        path = "/jobs/" + second["id"]
        assert "complete" in client.get(path + "/events").text
        assert "Ice floats [1]" in client.get(path + "/report").text
        assert len(client.get("/jobs").json()) == 2
