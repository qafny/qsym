from asts.qafny.program import QafnyProgramVisitor
from asts.qafny.nodes import *


class SubstAExp(QafnyProgramVisitor):

    def __init__(self, id: str, e : QXAExp):
        #replace all occurrences of id with e
        self.id = id
        self.exp = e

    def visitQSpec(self, ctx: QXQSpec):
        loc = []
        for elem in ctx.locus():
            loc += [elem.accept(self)]
        v = ctx.state().accept(self)
        return QXQSpec(loc, ctx.qty(), v)

    def visitHad(self, ctx: QXHad):
        return ctx

    def visitSKet(self, ctx: QXSKet):
        return QXSKet(ctx.vector().accept(self))

    def visitVKet(self, ctx: QXVKet):
        return QXVKet(ctx.vector().accept(self))

    def visitQRange(self, ctx: QXQRange):
        v = ctx.crange().accept(self)
        return QXQRange(ctx.location(), crange=v)

    def visitCRange(self, ctx: QXCRange):
        l = ctx.left().accept(self)
        r = ctx.right().accept(self)
        return QXCRange(l, r)

    def visitTensor(self, ctx: QXTensor):
        ks = []
        for elem in ctx.kets():
            ks += [elem.accept(self)]
        ran = None
        if ctx.range() is not None:
            ran = ctx.range().accept(self)
        return QXTensor(ks, ctx.ID(), ran)

    def visitSum(self, ctx: QXSum):
        sums = []
        for elem in ctx.sums():
            sums += [elem.accept(self)]

        visited_tensor = ctx.kets().accept(self)

        return QXSum(sums, ctx.amp().accept(self), visited_tensor)

    def visitPart(self, ctx: QXPart):
        qnum = ctx.qnum().accept(self)
        fname = ctx.fname().accept(self)
        tamp = ctx.trueAmp().accept(self)
        famp = ctx.falseAmp().accept(self)
        return QXPart(qnum, fname, tamp, famp)

    def visitCon(self, ctx: QXCon):
        v = ctx.range().accept(self)
        return QXCon(ctx.ID(), v, ctx.condition())

    def visitBind(self, ctx: QXBind):
        if ctx.ID() == self.id:
            return self.exp
        return ctx

    def visitNum(self, ctx: QXNum):
        if str(ctx.num()) == self.id:
            return self.exp
        return ctx

    def visitBin(self, ctx: QXBin):
        return QXBin(ctx.op(), ctx.left().accept(self), ctx.right().accept(self))


    def visitUni(self, ctx: QXUni):
        return QXUni(ctx.op(), ctx.next().accept(self))


    def visitQIndex(self, ctx: QXQIndex):
        return QXQIndex(ctx.ID(), ctx.index().accept(self))
    
    def visitCall(self, ctx: QXCall):
        new_exps = [e.accept(self) for e in ctx.exps()]
        print(f"\n new_exps: {new_exps}, {self.id}, {self.exp}")
        return QXCall(ctx.ID(), new_exps, ctx.inverse(), ctx.line_number())
