from asts.qafny.nodes import *
from asts.qafny.program import QafnyProgramVisitor


class QafnyBindingChecker(QafnyProgramVisitor):

    def __init__(self):
        pass

    def visitBin(self, ctx: QXBin):
        return  ctx.left().accept(self) + ctx.right().accept(self)
    
    def visitBind(self, ctx: QXBind):
        return [ctx]
    
    def visitNum(self, ctx: QXNum):
        return []