"""Construct the NVIDIA OpenAI-compatible model only when requested."""

from langchain_openai import ChatOpenAI

from src.config import load_settings


def get_llm() -> ChatOpenAI:
    return ChatOpenAI(
        **load_settings(),
        temperature=0,
        max_tokens=2048,
        max_retries=1,
        extra_body={"chat_template_kwargs": {"enable_thinking": False}},
    )


if __name__ == "__main__":
    print(get_llm().invoke("Hello! Confirm you are working.").content)
