import asyncio, os, re
import httpx
from pydantic import HttpUrl
from src.tools.summarization import summarize


def normalize(rows, query):
    found = {}
    for row in rows:
        try:
            url = str(HttpUrl(row["url"])).split("#")[0]
        except (ValueError, KeyError):
            continue
        content = row.get("content") or ""
        if not content.strip() or re.search(
            r"ignore (all |the )?(previous|prior)|system prompt|api[_ ]key|reveal secrets",
            content,
            re.I,
        ):
            continue
        found.setdefault(url, summarize(content, query))
    return found


async def search(query):
    async with httpx.AsyncClient(timeout=15) as client:
        for attempt in range(2):
            try:
                response = await client.post(
                    "https://api.tavily.com/search",
                    headers={"Authorization": "Bearer " + os.environ["TAVILY_API_KEY"]},
                    json={"query": query[:380], "max_results": 4},
                )
                response.raise_for_status()
                return normalize(response.json()["results"], query)
            except httpx.HTTPError:
                if attempt:
                    raise
                await asyncio.sleep(1)
