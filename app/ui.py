import os, time
import httpx
import streamlit as st

st.set_page_config(page_title="Bavly Research", page_icon="🔎")
api = os.getenv("RESEARCH_API", "http://127.0.0.1:8117")
st.title("Bavly Research")
try:
    jobs = httpx.get(api + "/jobs").raise_for_status().json()
    with st.sidebar:
        if st.button("New conversation", width="stretch"):
            st.session_state.pop("active", None)
            st.rerun()
        multi = st.toggle("Parallel researchers", True)
        library = st.toggle("Include local project guide", False)
        st.subheader("Recent research")
        for row in jobs:
            if st.button(row["prompt"][:55], key=row["id"], width="stretch"):
                st.session_state.active = row["id"]
    active = st.session_state.get("active")
    thread = None
    if active:
        job = httpx.get(api + "/jobs/" + active).raise_for_status().json()
        thread = job["thread"]
        st.caption("Your question")
        st.write(job["prompt"])
        events = job["events"]
        if job["status"] == "running":
            st.info(events[-1]["stage"] if events else "Starting research…")
            if events:
                st.caption(
                    f"{events[-1]['seconds']} seconds · {events[-1]['tokens']:,} tokens"
                )
            time.sleep(1)
            st.rerun()
        for warning in job["warnings"]:
            st.warning(warning)
        if job["status"] == "failed":
            st.error(job["answer"])
        else:
            st.markdown(job["answer"])
        if job["sources"]:
            st.download_button(
                "Download Markdown", job["answer"], "research.md", "text/markdown"
            )
        with st.expander("Research activity"):
            for event in events:
                st.text(
                    f"{event['seconds']}s · {event['stage']} · {event['tokens']} tokens"
                )
    else:
        st.subheader("What would you like to find out?")
        st.write(
            "Ask a question or compare two options. I’ll look for evidence and link the sources so you can check them."
        )
        st.caption(
            "Try asking how Python handles failures in TaskGroup and asyncio.gather."
        )
    if prompt := st.chat_input(
        "Ask a follow-up" if active else "Ask a research question", max_chars=2400
    ):
        response = httpx.post(
            api + "/jobs",
            json=dict(prompt=prompt, thread=thread, multi=multi, library=library),
        )
        st.session_state.active = response.raise_for_status().json()["id"]
        st.rerun()
except httpx.HTTPError as exc:
    st.error(
        f"Couldn’t reach the research service ({type(exc).__name__}). Check the API and retry."
    )
