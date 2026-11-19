import antlr4


def isAntlrNode(obj):
    return isinstance(obj, antlr4.tree.Tree.TerminalNodeImpl)


def coerceStr(obj):
    return obj.getText() if isAntlrNode(obj) else str(obj)
