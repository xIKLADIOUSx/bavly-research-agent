import asyncio, json, sqlite3, logging
from contextlib import asynccontextmanager, closing
from pathlib import Path
from uuid import UUID, uuid4
from typing import Literal
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse, PlainTextResponse
from pydantic import BaseModel, Field, ConfigDict
from src.research import Run
from src.workflow import research

db = Path("artifacts/jobs.sqlite")
tasks = set()
logging.getLogger("research").setLevel(logging.INFO)
logging.getLogger("research").addHandler(logging.StreamHandler())


class Request(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    prompt: str = Field(min_length=1, max_length=2400)
    thread: UUID | None = None
    multi: bool = True
    library: bool = False


class Job(Request):
    id: UUID
    status: Literal["running", "complete", "clarify", "failed"] = "running"
    events: list[dict] = []
    answer: str = ""
    sources: list[str] = []
    warnings: list[str] = []


def sql(statement, args=()):
    with closing(sqlite3.connect(db)) as conn, conn:
        return conn.execute(statement, args).fetchall()


def save(job):
    sql(
        "INSERT INTO jobs VALUES(?,?,?) ON CONFLICT(id) DO UPDATE SET body=excluded.body",
        (str(job.id), str(job.thread), job.model_dump_json()),
    )


def load(where="", args=()):
    return [
        Job.model_validate_json(row[0])
        for row in sql("SELECT body FROM jobs " + where, args)
    ]


@asynccontextmanager
async def lifespan(app):
    db.parent.mkdir(exist_ok=True)
    sql("CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY, thread TEXT, body TEXT)")
    for job in load("WHERE json_extract(body,'$.status')='running'"):
        job.status = "failed"
        job.answer = "The server restarted. Please retry."
        save(job)
    yield
    for task in list(tasks):
        task.cancel()
    await asyncio.gather(*tasks, return_exceptions=True)


app = FastAPI(lifespan=lifespan)


async def execute(job, history):
    def update(event):
        job.events.append(event)
        save(job)

    try:
        async with asyncio.timeout(400):
            result = await research(Run(update), history, job.multi, job.library)
        job.answer = result["question"] or result["report"]
        job.status = "clarify" if result["question"] else "complete"
        job.sources = result.get("sources", [])
        job.warnings = result.get("warnings", [])
        if job.sources:
            (db.parent / f"{job.id}.md").write_text(job.answer, encoding="utf8")
    except Exception as exc:
        job.status = "failed"
        job.answer = f"Research stopped ({type(exc).__name__}). Check the provider settings and try again."
    save(job)


@app.post("/jobs", status_code=202)
async def start(request: Request) -> Job:
    previous = (
        load("WHERE thread=? ORDER BY rowid DESC LIMIT 6", (str(request.thread),))
        if request.thread
        else []
    )
    if previous and previous[0].status == "running":
        raise HTTPException(409, "Thread busy")
    history = [
        {"user": j.prompt, "assistant": j.answer[:2000]}
        for j in reversed(previous)
        if j.status != "failed"
    ]
    history.append({"user": request.prompt})
    job = Job(
        **request.model_dump(exclude={"thread"}),
        thread=request.thread or uuid4(),
        id=uuid4(),
    )
    save(job)
    task = asyncio.create_task(execute(job, history))
    tasks.add(task)
    task.add_done_callback(tasks.discard)
    return job


@app.get("/jobs")
def history() -> list[Job]:
    return load("ORDER BY rowid DESC LIMIT 50")


@app.get("/jobs/{job_id}")
def get(job_id: UUID) -> Job:
    rows = load("WHERE id=?", (str(job_id),))
    if not rows:
        raise HTTPException(404, "Unknown job")
    return rows[0]


@app.get("/jobs/{job_id}/events")
async def stream(job_id: UUID):
    get(job_id)

    async def events():
        index = 0
        while True:
            job = get(job_id)
            for event in job.events[index:]:
                yield "data: " + json.dumps(event) + "\n\n"
                index += 1
            if job.status != "running":
                yield "data: " + json.dumps({"status": job.status}) + "\n\n"
                return
            await asyncio.sleep(0.5)

    return StreamingResponse(events(), media_type="text/event-stream")


@app.get("/jobs/{job_id}/report")
def download(job_id: UUID):
    job = get(job_id)
    if job.status != "complete":
        raise HTTPException(409, "Report unavailable")
    return PlainTextResponse(
        job.answer,
        media_type="text/markdown",
        headers={"Content-Disposition": f"attachment; filename={job_id}.md"},
    )
