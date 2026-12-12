"""A deliberately small custom tool: no eval, shell, or file access."""

from typing import Literal

from langchain_core.tools import tool
from pydantic import BaseModel, FiniteFloat, TypeAdapter


class ArithmeticInput(BaseModel):
    operation: Literal["add", "multiply"]
    a: FiniteFloat
    b: FiniteFloat


finite_number = TypeAdapter(FiniteFloat)


@tool(args_schema=ArithmeticInput)
def arithmetic(operation: str, a: float, b: float) -> float:
    """Add or multiply two numbers. Use for all requested arithmetic calculations."""
    result = a + b if operation == "add" else a * b
    return finite_number.validate_python(result)
