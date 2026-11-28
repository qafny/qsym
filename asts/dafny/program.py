from typing import List

from asts.dafny.nodes import *
from asts.dafny.base import DafnyAbstractProgramVisitor


class DafnyProgramVisitor(DafnyAbstractProgramVisitor):

    def visit(self, ctx):
        match ctx:
            case DXMethod():
                return self.visitMethod(ctx)
            case DXProgram():
                return self.visitProgram(ctx)
            case DXAssert():
                return self.visitAssert(ctx)
            case DXInit():
                return self.visitInit(ctx)
            case DXBind():
                return self.visitBind(ctx)
            case DXAssign():
                return self.visitAssign(ctx)
            case DXIf():
                return self.visitIf(ctx)
            case DXWhile():
                return self.visitWhile(ctx)
            case DXCall():
                return self.visitCall(ctx)
            case SType():
                return self.visitSType(ctx)
            case SeqType():
                return self.visitSeqType(ctx)
            case FunType():
                return self.visitFunType(ctx)
            case DXNot():
                return self.visitNot(ctx)
            case DXComp():
                return self.visitComp(ctx)
            case DXLogic():
                return self.visitLogic(ctx)
            case DXIndex():
                return self.visitIndex(ctx)
            case DXAll():
                return self.visitAll(ctx)
            case DXIfExp():
                return self.visitIfExp(ctx)
            case DXBin():
                return self.visitBin(ctx)
            case DXUni():
                return self.visitUni(ctx)
            case DXNum():
                return self.visitNum(ctx)
            case DXReal():
                return self.visitReal(ctx)
            case DXCast():
                return self.visitCast(ctx)
            case DXInRange():
                return self.visitInRange(ctx)
            case DXAssert():
                return self.visitAssert(ctx)
            case DXRequires():
                return self.visitRequires(ctx)
            case DXEnsures():
                return self.visitEnsures(ctx)
            case DXSeqComp():
                return self.visitSeqComp(ctx)
            case DXWitness():
                return self.visitWitness(ctx)
            case _:
                raise NotImplementedError(f"No visit method defined for {type(ctx)}")

    def visitMethod(self, ctx: DXMethod):
        for bindelem in ctx.bindings():
            bindelem.accept(self)

        for reelem in ctx.returns():
            reelem.accept(self)

        for condelem in ctx.conds():
            condelem.accept(self)

        for stmtelem in ctx.stmts():
            stmtelem.accept(self)

    def visitProgram(self, ctx: DXProgram):
        for elem in ctx.method():
            elem.accept(self)

    def visitAssert(self, ctx: DXAssert):
        return ctx.spec().accept(self)

    def visitRequires(self, ctx: DXRequires):
        return ctx.spec().accept(self)

    def visitEnsures(self, ctx: DXEnsures):
        return ctx.spec().accept(self)

    def visitInit(self, ctx: DXInit):
        return ctx.binding().accept(self)

    def visitInRange(self, ctx: DXInRange):
        ctx.bind().accept(self)
        ctx.left().accept(self)
        ctx.right().accept(self)

    def visitBind(self, ctx: DXBind):
        if ctx.type() is not None:
            ctx.type().accept(self)
        return ctx.ID()

    def visitAssign(self, ctx: DXAssign):
        return ctx.exp().accept(self)

    def visitIf(self, ctx: DXIf):
        ctx.cond().accept(self)
        ctx.left().accept(self)
        ctx.right().accept(self)

    def visitWhile(self, ctx: DXWhile):
        ctx.cond().accept(self)
        for elem in ctx.stmts():
            elem.accept(self)

    def visitCall(self, ctx: DXCall):
        for elem in ctx.exps():
            elem.accept(self)
        return ctx.ID()

    def visitSType(self, ctx: SType):
        return ctx.type()

    def visitSeqType(self, ctx: SeqType):
        return ctx.type().accept(self)

    def visitFunType(self, ctx: FunType):
        ctx.left().accept(self)
        ctx.right().accept(self)

    def visitNot(self, ctx: DXNot):
        return ctx.next().accept(self)

    def visitComp(self, ctx: DXComp):
        #        print('\nvisitComp', ctx)
        ctx.left().accept(self)
        ctx.right().accept(self)

    def visitLogic(self, ctx: DXLogic):
        ctx.left().accept(self)
        ctx.right().accept(self)

    def visitIndex(self, ctx: DXIndex):
        ctx.bind().accept(self)
        ctx.index().accept(self)

    def visitAll(self, ctx: DXAll):
        ctx.bind().accept(self)
        ctx.next().accept(self)

    def visitBin(self, ctx: DXBin):
        ctx.left().accept(self)
        ctx.right().accept(self)
        return ctx.op()

    def visitIfExp(self, ctx: DXIfExp):
        ctx.bexp().accept(self)
        ctx.left().accept(self)
        ctx.right().accept(self)
        return True

    def visitUni(self, ctx: DXUni):
        ctx.next().accept(self)
        return ctx.op()

    def visitNum(self, ctx: DXNum):
        return ctx.val()

    def visitReal(self, ctx: DXReal):
        return ctx.real()

    def visitCast(self, ctx: DXCast):
        ctx.type().accept(self)
        ctx.next().accept(self)

    def visitLength(self, ctx: DXLength):
        ctx.var().accept(self)

    def visitSeqComp(self, ctx: DXSeqComp):
        #        print('\n okay, lets see TPV', ctx)
        ctx.size().accept(self)
        ctx.idx().accept(self)
        ctx.spec().accept(self) if ctx.spec() is not None else None
        ctx.lambd().accept(self)

    def visitWitness(self, ctx: DXWitness):
        ctx.bind().accept(self)
        ctx.constrs().accept(self)
        return ctx


class DafnyProgramGenerator(DafnyProgramVisitor):

    def visitMethod(self, ctx: DXMethod):
        bindings = [binding.accept(self) for binding in ctx.bindings()]
        returns = [returne.accept(self) for returne in ctx.returns()]
        conds = [cond.accept(self) for cond in ctx.conds()]
        stmts = [stmt.accept(self) for stmt in ctx.stmts()]

        return DXMethod(ctx.ID(), ctx.axiom(), bindings, returns, conds, stmts, ctx.is_function(), ctx.line())

    def visitProgram(self, ctx: DXProgram):
        methods = []
        for method in ctx.method():
            methods.append(method.accept(self))

        return DXProgram(methods, ctx.line())

    def visitAll(self, ctx: DXAll):
        bind = ctx.bind().accept(self)
        next = ctx.next().accept(self)

        return DXAll(bind, next, ctx.line())

    def visitNot(self, ctx: DXNot):
        next = ctx.next().accept(self)

        return DXNot(next, ctx.line())

    def visitComp(self, ctx: DXComp):
        left = ctx.left().accept(self)
        right = ctx.right().accept(self)

        return DXComp(ctx.op(), left, right, ctx.line())

    def visitInRange(self, ctx: DXInRange):
        x = ctx.bind().accept(self)
        left = ctx.left().accept(self)
        right = ctx.right().accept(self)

        return DXInRange(x, left, right, ctx.line())

    def visitAssert(self, ctx: DXAssert):
        spec = ctx.spec().accept(self)

        return DXAssert(spec, ctx.line())

    def visitRequires(self, ctx: DXRequires):
        spec = ctx.spec().accept(self)

        return DXRequires(spec, ctx.line())

    def visitEnsures(self, ctx: DXEnsures):
        spec = ctx.spec().accept(self)

        return DXEnsures(spec, ctx.line())

    def visitInit(self, ctx: DXInit):
        binding = ctx.binding().accept(self)
        exp = ctx.exp().accept(self) if ctx.exp() else None

        return DXInit(binding, exp, ctx.line())

    def visitAssign(self, ctx: DXAssign):
        ids = [idx.accept(self) for idx in ctx.ids()]
        exp = ctx.exp().accept(self)

        return DXAssign(ids, exp, ctx.init(), ctx.line())

    def visitIf(self, ctx: DXIf):
        cond = ctx.cond().accept(self)
        left = [stmt.accept(self) for stmt in ctx.left()]
        right = [stmt.accept(self) for stmt in ctx.right()]

        return DXIf(cond, left, right, ctx.line())

    def visitWhile(self, ctx: DXWhile):
        cond = ctx.cond().accept(self)
        stmts = [stmt.accept(self) for stmt in ctx.stmts()]
        inv = [spec.accept(self) for spec in ctx.inv()]

        return DXWhile(cond, stmts, inv, ctx.line())

    def visitIndex(self, ctx: DXIndex):
        idx = ctx.bind().accept(self)
        index = ctx.index().accept(self)

        return DXIndex(idx, index, ctx.line())

    def visitBin(self, ctx: DXBin):
        left = ctx.left().accept(self)
        right = ctx.right().accept(self)

        return DXBin(ctx.op(), left, right, ctx.line())

    def visitIfExp(self, ctx: DXIfExp):
        bexp = ctx.bexp().accept(self)
        left = ctx.left().accept(self)
        right = ctx.right().accept(self)

        return DXIfExp(bexp, left, right, ctx.line())

    def visitUni(self, ctx: DXUni):
        next = ctx.next().accept(self)

        return DXUni(ctx.op(), next, ctx.line())

    def visitBind(self, ctx: DXBind):
        ty = ctx.type().accept(self) if ctx.type() else None

        return DXBind(ctx.ID(), ty, ctx.num(), ctx.line())

    def visitNum(self, ctx: DXNum):
        return DXNum(ctx.val(), ctx.line())

    def visitReal(self, ctx: DXReal):
        return DXReal(ctx.real(), ctx.line())

    def visitCast(self, ctx: DXCast):
        stype = ctx.type().accept(self)
        next = ctx.next().accept(self)

        return DXCast(stype, next, ctx.line())

    def visitCall(self, ctx: DXCall):
        exps = [exp.accept(self) for exp in ctx.exps()]

        return DXCall(ctx.ID(), exps, ctx.end(), ctx.line())

    def visitSType(self, ctx: SType):
        return SType(ctx.type(), ctx.line())

    def visitSeqType(self, ctx: SeqType):
        ty = ctx.type().accept(self)

        return SeqType(ty, ctx.line())

    def visitFunType(self, ctx: FunType):
        left = ctx.left().accept(self)
        right = ctx.right().accept(self)

        return FunType(left, right, ctx.line())
