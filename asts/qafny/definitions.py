from typing import Union, TypeVar

import antlr4

id_t = Union[str, antlr4.tree.Tree.TerminalNodeImpl]
T = TypeVar("T")
V = TypeVar("V")
