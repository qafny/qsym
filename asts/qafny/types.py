from typing import Union, TypeVar
import antlr4

# ────────── Types ──────────
id_t = Union[str, antlr4.tree.Tree.TerminalNodeImpl]
T = TypeVar("T")
V = TypeVar("V")
