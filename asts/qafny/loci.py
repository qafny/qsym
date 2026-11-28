from asts.qafny.nodes import *
from asts.qafny.helpers import joinLocus
from asts.qafny.program import QafnyProgramVisitor


class QafnyLocusChecker(QafnyProgramVisitor):

    def __init__(self):
        self.renv = []

    def visitAssert(self, ctx: QXAssert):
        if isinstance(ctx.spec(), QXQSpec):
            self.renv= joinLocus(ctx.spec().locus(), self.renv)
        return True

    def visitInit(self, ctx: QXInit):
        return True

    def visitCast(self, ctx: QXCast):
        self.renv= joinLocus(ctx.locus(), self.renv)
        return True

    def visitBind(self, ctx: QXBind):
        return True

    def visitQAssign(self, ctx: QXQAssign):
        self.renv= joinLocus(ctx.locus(), self.renv)
        return True

    def visitMeasure(self, ctx: QXMeasure):
        return False

    def visitCAssign(self, ctx: QXCAssign):
        return True

    def visitIf(self, ctx: QXIf):
        if isinstance(ctx.bexp(), QXBool):
            for elem in ctx.stmts():
                elem.accept(self)
                return True

        if isinstance(ctx.bexp(), QXQBool):
            ctx.bexp().accept(self)
            for elem in ctx.stmts():
                elem.accept(self)

    def visitFor(self, ctx: QXFor):
        ctx.crange().accept(self)

        for ielem in ctx.inv():
            ielem.accept(self)

        for elem in ctx.stmts():
            elem.accept(self)
        return True

    def visitCall(self, ctx: QXCall):
        for elem in ctx.exps():
            elem.accept(self)
        return True

    def visitCon(self, ctx: QXCon):
        self.renv= joinLocus([QXQRange(ctx.ID(), ctx.range())], self.renv)
        return True

    def visitQIndex(self, ctx: QXQIndex):
        if isinstance(ctx.index(), QXNum):
            #this makes sure the conds is first locus
            self.renv = joinLocus([QXQRange(ctx.ID(), QXCRange(ctx.index(), QXNum(ctx.index().num() + 1)))], self.renv)
        else:
            self.renv = joinLocus([QXQRange(ctx.ID(), QXCRange(ctx.index(), QXBin("+", ctx.index(), QXNum(1))))], self.renv)
        return True

    def visitQNot(self, ctx: QXQNot):
        return ctx.next().accept(self)

    def visitQRange(self, ctx: QXQRange):
        self.renv = joinLocus([ctx], self.renv)
        return True

    def visitQComp(self, ctx: QXQComp):
        v1 = ctx.left().accept(self)
        v2 = ctx.right().accept(self)
        v3 = ctx.index().accept(self)
        return v1 and v2 and v3

    def visitBin(self, ctx: QXBin):
        v1 = ctx.left().accept(self)
        v2 = ctx.right().accept(self)
        return v1 and v2

    def visitUni(self, ctx: QXUni):
        v = ctx.next().accept(self)
        return v
