from asts.qafny.nodes import *
from asts.qafny.base import QafnyAbstractProgramVisitor


class QafnyProgramVisitor(QafnyAbstractProgramVisitor):

    def visit(self, ctx):
        match ctx:
            case QXProgram():
                return self.visitProgram(ctx)
            case QXInclude():
                return self.visitInclude(ctx)
            case QXMethod():
                return self.visitMethod(ctx)
            case QXFunction():
                return self.visitFunction(ctx)
            case QXLemma():
                return self.visitLemma(ctx)
            case QXPredicate():
                return self.visitPredicate(ctx)
            case QXRequires():
                return self.visitRequires(ctx)
            case QXEnsures():
                return self.visitEnsures(ctx)
            case QXInvariant():
                return self.visitInvariant(ctx)
            case QXDecreases():
                return self.visitDecreases(ctx)
            case QXSeparates():
                return self.visitSeparates(ctx)
            case QXAssert():
                return self.visitAssert(ctx)
            case QXBreak():
                return self.visitBreak(ctx)
            case QXCall():
                return self.visitCall(ctx)
            case QXCallStmt():
                return self.visitCallStmt(ctx)
            case QXCAssign():
                return self.visitCAssign(ctx)
            case QXCast():
                return self.visitCast(ctx)
            case QXFor():
                return self.visitFor(ctx)
            case QXIf():
                return self.visitIf(ctx)
            case QXInit():
                return self.visitInit(ctx)
            case QXMeasure():
                return self.visitMeasure(ctx)
            case QXMeasureAbort():
                return self.visitMeasureAbort(ctx)
            case QXQAssign():
                return self.visitQAssign(ctx)
            case QXQCreate():
                return self.visitQCreate(ctx)
            case QXReturn():
                return self.visitReturn(ctx)
            case QXWhile():
                return self.visitWhile(ctx)
            case QXPartPredicate():
                return self.visitPartPredicate(ctx)
            case QXPartsection():
                return self.visitPartsection(ctx)
            case QXPart():
                return self.visitPart(ctx)
            case QXPartWithPredicates():
                return self.visitPartWithPredicates(ctx)
            case QXPartGroup():
                return self.visitPartGroup(ctx)
            case QXPartLambda():
                return self.visitPartLambda(ctx)
            case QXPartWithSections():
                return self.visitPartWithSections(ctx)
            case TySingle():
                return self.visitSingleT(ctx)
            case TyArray():
                return self.visitArrayT(ctx)
            case TySet():
                return self.visitTySet(ctx)
            case TyQ():
                return self.visitQ(ctx)
            case TyFun():
                return self.visitFun(ctx)
            case TyNor():
                return self.visitNor(ctx)
            case TyHad():
                return self.visitTyHad(ctx)
            case TyEn():
                return self.visitEn(ctx)
            case TyAA():
                return self.visitAA(ctx)
            case QXBin():
                return self.visitBin(ctx)
            case QXBind():
                return self.visitBind(ctx)
            case QXIfExp():
                return self.visitIfExp(ctx)
            case QXMemberAccess():
                return self.visitMemberAccess(ctx)
            case QXNegation():
                return self.visitNegation(ctx)
            case QXQIndex():
                return self.visitQIndex(ctx)
            case QXSumAExp():
                return self.visitSumAExp(ctx)
            case QXUni():
                return self.visitUni(ctx)
            case QXComp():
                return self.visitBool(ctx)
            case QXCNot():
                return self.visitCNot(ctx)
            case QXLogic():
                return self.visitLogic(ctx)
            case QXQComp():
                return self.visitQComp(ctx)
            case QXQNot():
                return self.visitQNot(ctx)
            case QXQSpec():
                return self.visitQSpec(ctx)
            case QXAll():
                return self.visitAll(ctx)
            case QXSum():
                return self.visitSum(ctx)
            case QXTensor():
                return self.visitTensor(ctx)
            case QXSKet():
                return self.visitSKet(ctx)
            case QXVKet():
                return self.visitVKet(ctx)
            case QXOracle():
                return self.visitOracle(ctx)
            case QXSingle():
                return self.visitSingle(ctx)
            case QXCon():
                return self.visitCon(ctx)
            case QXCRange():
                return self.visitCRange(ctx)
            case QXNum():
                return self.visitNum(ctx)
            case QXBoolLiteral():
                return self.visitBoolLiteral(ctx)
            case QXHad():
                return self.visitHad(ctx)
            case QXSet():
                return self.visitSet(ctx)
            case QXQRange():
                return self.visitQRange(ctx)
            case _:
                raise NotImplementedError(f"No visit method defined for {type(ctx)}")

    # ────────── Root Node ──────────
    def visitProgram(self, ctx: QXProgram):
        for elem in ctx.method():
            elem.accept(self)

    # ────────── Top level ──────────
    def visitInclude(self, ctx: QXInclude):
        return ctx.path()

    def visitMethod(self, ctx: QXMethod):
        for bindelem in ctx.bindings():
            bindelem.accept(self)

        for reelem in ctx.returns():
            reelem.accept(self)

        for condelem in ctx.conds():
            condelem.accept(self)

        for stmtelem in ctx.stmts():
            stmtelem.accept(self)

    def visitFunction(self, ctx: QXFunction):
        for bindelem in ctx.bindings():
            bindelem.accept(self)

        ctx.return_type().accept(self)

        ctx.arith_expr().accept(self)

    def visitLemma(self, ctx: QXLemma):
        for bindelem in ctx.bindings():
            bindelem.accept(self)

        for condelem in ctx.conds():
            condelem.accept(self)

    def visitPredicate(self, ctx: QXPredicate):
        for bindelem in ctx.bindings():
            bindelem.accept(self)

        ctx.arith_expr().accept(self)

    # ────────── Conditions ──────────
    def visitRequires(self, ctx: QXRequires):
        return ctx.spec().accept(self)

    def visitEnsures(self, ctx: QXEnsures):
        return ctx.spec().accept(self)

    def visitInvariant(self, ctx: QXInvariant):
        return ctx.spec().accept(self)

    def visitDecreases(self, ctx: QXDecreases):
        return ctx.aexp().accept(self)

    def visitSeparates(self, ctx: QXSeparates):
        return ctx.locus().accept(self)

    # ────────── Statements ──────────
    def visitAssert(self, ctx: QXAssert):
        return ctx.spec().accept(self)

    def visitBreak(self, ctx: QXBreak):
        return 'break'

    def visitCall(self, ctx: QXCall):
        for elem in ctx.exps():
            elem.accept(self)
        return ctx.ID()
    
    def visitCallStmt(self, ctx: QXCallStmt):
        call_expr = ctx.call_expr()
        return call_expr.accept(self)

    def visitCAssign(self, ctx: QXCAssign):
        ctx.aexp().accept(self)
        return ctx.ids()

    def visitCast(self, ctx: QXCast):
        ctx.qty().accept(self)
        for elem in ctx.locus():
            elem.accept(self)

    def visitFor(self, ctx: QXFor):
        ctx.crange().accept(self)

        for ielem in ctx.conds():
            ielem.accept(self)

        for elem in ctx.stmts():
            elem.accept(self)

        return ctx.ID()

    def visitIf(self, ctx: QXIf):
        ctx.bexp().accept(self)
        for elem in ctx.stmts():
            elem.accept(self)

        if ctx.else_stmts():
            for elem in ctx.else_stmts():
                elem.accept(self)

    def visitInit(self, ctx: QXInit):
        return ctx.binding().accept(self)

    def visitMeasure(self, ctx: QXMeasure):
        for elem in ctx.locus():
            elem.accept(self)
        if ctx.res() is not None:
            ctx.res().accept(self)
        return ctx.ids()

    def visitMeasureAbort(self, ctx: QXMeasureAbort):
        for elem in ctx.locus():
            elem.accept(self)
        if ctx.res() is not None:
            ctx.res().accept(self)
        return ctx.ids()

    def visitQAssign(self, ctx: QXQAssign):
        for elem in ctx.location():
            elem.accept(self)
        return ctx.exp().accept(self)

    def visitQCreate(self, ctx: QXQCreate):
        ctx.qrange().accept(self)
        return ctx.size().accept(self)

    def visitReturn(self, ctx: QXReturn):
        return ctx.ids()

    def visitWhile(self, ctx: QXWhile):
        ctx.bexp().accept(self)
        for cond in ctx.conds():
            cond.accept(self)
        for stmt in ctx.stmts():
            stmt.accept(self)

    # ────────── Partition ──────────
    def visitPartPredicate(self, ctx: QXPartPredicate):
        ctx.amplitude().accept(self)
        ctx.predicate().accept(self)

    def visitPartsection(self, ctx: QXPartsection):
        ctx.amplitude().accept(self)
        ctx.ket().accept(self)
        ctx.predicate().accept(self)

    def visitPart(self, ctx: QXPart):
        ctx.qnum().accept(self)
        ctx.fname().accept(self)
        ctx.trueAmp().accept(self)
        ctx.falseAmp().accept(self)

    def visitPartWithPredicates(self, ctx: QXPartWithPredicates):
        ctx.qnum().accept(self)
        ctx.truePred().accept(self)
        ctx.falsePred().accept(self)

    def visitPartGroup(self, ctx: QXPartGroup):
        ctx.fpred().accept(self) if not isinstance(ctx.fpred(), str) else ctx.fpred()
        ctx.bool().accept(self)
        ctx.amplitude().accept(self)

    def visitPartLambda(self, ctx: QXPartLambda):
        ctx.fpred().accept(self)
        ctx.amplitude().accept(self)

    def visitPartWithSections(self, ctx: QXPartWithSections):
        for section in ctx.sections():
            section.accept(self)

    # ────────── Types ──────────
    def visitSingleT(self, ctx: TySingle):
        return ctx.type()

    def visitArrayT(self, ctx: TyArray):
        ctx.num().accept(self)
        return ctx.type().accept(self)

    def visitTySet(self, ctx: TySet):
        return ctx.type().accept(self)

    def visitQ(self, ctx: TyQ):
        return ctx.flag().accept(self)

    def visitFun(self, ctx: TyFun):
        for param in ctx.params():
            param.accept(self)
        ctx.return_type().accept(self)

    # ────────── Quantum types ──────────
    def visitNor(self, ctx: TyNor):
        return "nor"

    def visitTyHad(self, ctx: TyHad):
        return "had"

    def visitEn(self, ctx: TyEn):
        return ctx.flag().accept(self)

    def visitAA(self, ctx: TyAA):
        return "aa"

    # ────────── Arithmetic expressions ──────────
    def visitBin(self, ctx: QXBin):
        ctx.left().accept(self)
        ctx.right().accept(self)
        return ctx.op()

    def visitBind(self, ctx: QXBind):
        if ctx.type() is not None:
            ctx.type().accept(self)
        return ctx.ID()

    def visitIfExp(self, ctx: QXIfExp):
        ctx.bexp().accept(self)
        ctx.left().accept(self)
        ctx.right().accept(self)
        return True

    def visitMemberAccess(self, ctx: QXMemberAccess):
        return ctx.ids()

    def visitNegation(self, ctx: QXNegation):
        return ctx.aexp().accept(self)

    def visitQIndex(self, ctx: QXQIndex):
        i = ctx.index().accept(self)
        return ctx.ID() + '[' + str(i)  + ']'

    def visitSumAExp(self, ctx: QXSumAExp):
        ctx.sum().accept(self)
        return ctx.aexp().accept(self)

    def visitUni(self, ctx: QXUni):
        ctx.next().accept(self)
        return ctx.op()

    # ────────── Boolean expressions ──────────
    def visitBool(self, ctx: QXComp):
        ctx.left().accept(self)
        ctx.right().accept(self)
        return ctx.op()

    def visitCNot(self, ctx: QXCNot):
        return ctx.next().accept(self)

    def visitLogic(self, ctx: QXLogic):
        ctx.left().accept(self)
        ctx.right().accept(self)
        return ctx.op()

    def visitQComp(self, ctx: QXQComp):
        ctx.left().accept(self)
        ctx.right().accept(self)
        ctx.index().accept(self)
        return ctx.op()

    def visitQNot(self, ctx: QXQNot):
        return ctx.next().accept(self)

    def visitQSpec(self, ctx: QXQSpec):
        for elem in ctx.locus():
            elem.accept(self)
        for state in ctx.states():
            state.accept(self)
        return ctx.qty().accept(self)

    # ────────── Quantum states ──────────
    def visitAll(self, ctx: QXAll):
        ctx.bind().accept(self)
        ctx.bounds().accept(self)
        ctx.next().accept(self)

    def visitSum(self, ctx: QXSum):
        # for elem in ctx.kets():
        #     if isinstance(elem, list):
        #         for e in elem:
        #             e.accept(self)
        #     else:
        ctx.kets().accept(self)
        ctx.amp().accept(self)
        for elem in ctx.sums():
            elem.accept(self)

    def visitTensor(self, ctx: QXTensor):
        for elem in ctx.kets():
            if isinstance(elem, list):
                for e in elem:
                    e.accept(self)
            else:
                elem.accept(self)
        # if ctx.amp():
        #     ctx.amp().accept(self)
        if ctx.range():
            ctx.range().accept(self)
        return ctx.ID()

    def visitSKet(self, ctx: QXSKet):
        return ctx.vector().accept(self)

    def visitVKet(self, ctx: QXVKet):
        return ctx.vector().accept(self)

    # ────────── Quantum gates/applications ──────────
    def visitOracle(self, ctx: QXOracle):
        for binding in ctx.bindings():
            binding.accept(self)

        ctx.phase().accept(self)
        for elem in ctx.vectors():
            elem.accept(self)

    def visitSingle(self, ctx: QXSingle):
        return ctx.op()

    # ────────── Sums and ranges ──────────
    def visitCon(self, ctx: QXCon):
        ctx.range().accept(self)
        return ctx.ID()

    def visitCRange(self, ctx: QXCRange):
        if ctx.left() is not None:
            ctx.left().accept(self)
        if ctx.right() is not None:
            ctx.right().accept(self)

    # ────────── Literals ──────────
    def visitNum(self, ctx: QXNum):
        return ctx.num()

    def visitBoolLiteral(self, ctx: QXBoolLiteral):
        return ctx.value()

    def visitHad(self, ctx: QXHad):
        return ctx.state()

    def visitSet(self, ctx: QXSet):
        for member in ctx.members():
            member.accept(self)

    def visitQRange(self, ctx: QXQRange):
        ctx.crange().accept(self)

        if isinstance(ctx.location(), QXCall):
            return ctx.location().accept(self)
        else:
            return ctx.location()


class QafnyProgramGenerator(QafnyProgramVisitor):

    def visitProgram(self, ctx: QXProgram):
        stmts = [stmt.accept(self) for stmt in ctx.topLevelStmts()]
        return QXProgram(stmts, ctx.line_number())

    def visitInclude(self, ctx: QXInclude):
        return QXInclude(ctx.path(), ctx.line_number())

    def visitMethod(self, ctx: QXMethod):
        bindings = [binding.accept(self) for binding in ctx.bindings()]
        returns = [returne.accept(self) for returne in ctx.returns()]
        conds = [cond.accept(self) for cond in ctx.conds()]
        stmts = [stmt.accept(self) for stmt in ctx.stmts()]

        return QXMethod(ctx.ID(), ctx.axiom(), bindings, returns, conds, stmts, ctx.line_number())

    def visitFunction(self, ctx: QXFunction):
        bindings = [binding.accept(self) for binding in ctx.bindings()]
        rty = ctx.return_type().accept(self)
        arith_expr = ctx.arith_expr().accept(self)

        return QXFunction(ctx.ID(), ctx.axiom(), bindings, rty, arith_expr, ctx.line_number())

    def visitLemma(self, ctx: QXLemma):
        bindings = [binding.accept(self) for binding in ctx.bindings()]
        conds = [cond.accept(self) for cond in ctx.conds()]

        return QXLemma(ctx.ID(), ctx.axiom(), bindings, conds, ctx.line_number())

    def visitPredicate(self, ctx: QXPredicate):
        bindings = [binding.accept(self) for binding in ctx.bindings()]
        arith_expr = ctx.arith_expr().accept(self)

        return QXPredicate(ctx.ID(), bindings, arith_expr, ctx.line_number())

    def visitRequires(self, ctx: QXRequires):
        spec = ctx.spec().accept(self)

        return QXRequires(spec, ctx.line_number())

    def visitEnsures(self, ctx: QXEnsures):
        spec = ctx.spec().accept(self)

        return QXEnsures(spec, ctx.line_number())

    def visitInvariant(self, ctx: QXInvariant):
        spec = ctx.spec().accept(self)

        return QXInvariant(spec, ctx.line_number())

    def visitDecreases(self, ctx: QXDecreases):
        arith_expr = ctx.aexp().accept(self)

        return QXDecreases(arith_expr, ctx.line_number())

    def visitSeparates(self, ctx: QXSeparates):
        loci = [locus.accept(self) for locus in ctx.locus()]

        return QXSeparates(loci, ctx.line_number())

    def visitAssert(self, ctx: QXAssert):
        spec = ctx.spec().accept(self)

        return QXAssert(spec, ctx.line_number())

    def visitBreak(self, ctx: QXBreak):
        return QXBreak(ctx.line())

    def visitCall(self, ctx: QXCall):
        exps = [exp.accept(self) for exp in ctx.exps()]

        return QXCall(ctx.ID(), exps, ctx.inverse(), ctx.line_number())

    def visitCallStmt(self, ctx: QXCallStmt):
        exps = [exp.accept(self) for exp in ctx.exps()]

        return QXCall(ctx.ID(), exps, ctx.inverse(), ctx.line_number())

    def visitCAssign(self, ctx: QXCAssign):
        idx = ctx.ids().accept(self)
        expr = ctx.aexp().accept(self)

        return QXCAssign(idx, expr, ctx.line_number())

    def visitCast(self, ctx: QXCast):
        qty = ctx.qty().accept(self)
        loci = [locus.accept(self) for locus in ctx.locus()]

        return QXCast(qty, loci, ctx.line_number())

    def visitFor(self, ctx: QXFor):
        crange = ctx.crange().accept(self)
        conds = [cond.accept(self) for cond in ctx.conds()]
        stmts = [stmt.accept(self) for stmt in ctx.stmts()]

        return QXFor(crange, conds, stmts, ctx.line_number())

    def visitIf(self, ctx: QXIf):
        bexp = ctx.bexp().accept(self)
        stmts = [stmt.accept(self) for stmt in ctx.stmts()]
        else_stmts = [stmt.accept(self) for stmt in ctx.else_stmts()]

        return QXIf(bexp, stmts, else_stmts, ctx.line_number())

    def visitInit(self, ctx: QXInit):
        binding = ctx.binding().accept(self)

        return QXInit(binding, ctx.line_number())

    def visitMeasure(self, ctx: QXMeasure):
        idx = ctx.ids().accept(self)
        if isinstance(ctx.locus(), list):
            loci = [locus.accept(self) for locus in ctx.locus()]
        else:
            loci = ctx.locus()

        res = ctx.res().accept(self) if ctx.res() else None

        return QXMeasure(idx, loci, res, ctx.line_number())

    def visitMeasureAbort(self, ctx: QXMeasureAbort):
        loci = ctx.locus().accept(self)
        res = ctx.res().accept(self) if ctx.res() else None

        return QXMeasureAbort(loci, res, ctx.line_number())

    def visitQAssign(self, ctx: QXQAssign):
        if isinstance(ctx.location(), list):
            location = [lc.accept(self) for lc in ctx.location()]
        else:
            location = ctx.location()

        exp = ctx.exp().accept(self)

        return QXQAssign(location, exp, ctx.line_number())

    def visitQCreate(self, ctx: QXQCreate):
        qrange = ctx.qrange().accept(self)
        size = ctx.size().accept(self)

        return QXQCreate(qrange, size, ctx.line_number())

    def visitReturn(self, ctx: QXReturn):
        return QXReturn(ctx.ids(), ctx.line_number())

    def visitWhile(self, ctx: QXWhile):
        bexp = ctx.bexp().accept(self)
        conds = [cond.accept(self) for cond in ctx.conds()]
        stmts = [stmt.accept(self) for stmt in ctx.stmts()]

        return QXWhile(bexp, conds, stmts, ctx.line_number())

    def visitPartPredicate(self, ctx: QXPartPredicate):
        amplitude = ctx.amplitude().accept(self)
        predicate = ctx.predicate().accept(self)

        return QXPartPredicate(amplitude, predicate, ctx.line_number())

    def visitPartsection(self, ctx: QXPartsection):
        amplitude = ctx.amplitude().accept(self)
        ket = ctx.ket().accept(self)
        predicate = ctx.predicate().accept(self)

        return QXPartsection(amplitude, ket, predicate, ctx.line_number())

    def visitPart(self, ctx: QXPart):
        num = ctx.qnum().accept(self)
        fname = ctx.fname().accept(self)
        tamp = ctx.trueAmp().accept(self)
        famp = ctx.falseAmp().accept(self)

        return QXPart(num, fname, tamp, famp, ctx.line_number())

    def visitPartWithPredicates(self, ctx: QXPartWithPredicates):
        num = ctx.qnum().accept(self) if ctx.qnum() else None
        tp = ctx.truePred().accept(self)
        fp = ctx.falsePred().accept(self)

        return QXPartWithPredicates(num, tp, fp, ctx.line_number())

    def visitPartGroup(self, ctx: QXPartGroup):
        bool_lit = ctx.bool().accept(self)
        amplitude = ctx.amplitude().accept(self)

        return QXPartGroup(ctx.fpred(), bool_lit, amplitude, ctx.line_number())

    def visitPartLambda(self, ctx: QXPartLambda):
        amplitude = ctx.amplitude().accept(self)

        return QXPartLambda(ctx.fpred(), amplitude, ctx.line_number())

    def visitPartWithSections(self, ctx: QXPartWithSections):
        sections = [section.accept(self) for section in ctx.sections()]

        return QXPartWithSections(sections, ctx.line_number())

    def visitSingleT(self, ctx: TySingle):
        return TySingle(ctx.type(), ctx.line_number())

    def visitArrayT(self, ctx: TyArray):
        ty = ctx.type().accept(self)

        return TyArray(ty, ctx.line_number())

    def visitTySet(self, ctx: TySet):
        ty = ctx.type().accept(self)

        return TySet(ty, ctx.line_number())

    def visitQ(self, ctx: TyQ):
        flag = ctx.flag().accept(self)

        return TyQ(flag, ctx.line_number())

    def visitFun(self, ctx: TyFun):
        parameters = [param.accept(self) for param in ctx.params()]
        rty = ctx.return_type().accept(self)

        return TyFun(parameters, rty, ctx.line_number())

    def visitNor(self, ctx: TyNor):
        return TyNor(ctx.line_number())

    def visitTyHad(self, ctx: TyHad):
        return TyHad(ctx.line_number())

    def visitEn(self, ctx: TyEn):
        flag = ctx.flag().accept(self)

        return TyEn(flag, ctx.line_number())

    def visitAA(self, ctx: TyAA):
        flag = ctx.flag().accept(self)
        qrange = ctx.qrange().accept(self) if ctx.qrange() else None

        return TyAA(flag, qrange, ctx.line_number())

    def visitBin(self, ctx: QXBin):
        left = ctx.left().accept(self)
        right = ctx.right().accept(self)

        return QXBin(ctx.op(), left, right, ctx.line_number())

    def visitBind(self, ctx: QXBind):
        ty = ctx.type().accept(self)

        return QXBind(ctx.ID(), ty, ctx.line_number())

    def visitIfExp(self, ctx: QXIfExp):
        bexp = ctx.bexp().accept(self)
        left = ctx.left().accept(self)
        right = ctx.right().accept(self)

        return QXIfExp(bexp, left, right, ctx.line_number())

    def visitMemberAccess(self, ctx: QXMemberAccess):
        return QXMemberAccess(ctx.ids(), ctx.line_number())

    def visitNegation(self, ctx: QXNegation):
        aexp = ctx.aexp().accept(self)

        return QXNegation(aexp, ctx.line_number())

    def visitQIndex(self, ctx: QXQIndex):
        index = ctx.index().accept(self)

        return QXQIndex(ctx.ID(), index, ctx.line_number())

    def visitSumAExp(self, ctx: QXSumAExp):
        sumx = ctx.sum().accept(self)
        aexp = ctx.aexp().accept(self)

        return QXSumAExp(sumx, aexp, ctx.line_number())

    def visitUni(self, ctx: QXUni):
        next = ctx.next().accept(self)

        return QXUni(ctx.op(), next, ctx.line_number())

    def visitBool(self, ctx: QXComp):
        left = ctx.left().accept(self)
        right = ctx.right().accept(self)

        return QXBool(ctx.op(), left, right, ctx.line_number())

    def visitCNot(self, ctx: QXCNot):
        next = ctx.next().accept(self)

        return QXCNot(next, ctx.line_number())

    def visitLogic(self, ctx: QXLogic):
        left = ctx.left().accept(self)
        right = ctx.right().accept(self)

        return QXLogic(ctx.op(), left, right, ctx.line_number())

    def visitQComp(self, ctx: QXQComp):
        left = ctx.left().accept(self)
        right = ctx.right().accept(self)
        index = ctx.index().accept(self)

        return QXQComp(ctx.op(), left, right, index, ctx.line_number())

    def visitQNot(self, ctx: QXQNot):
        next = ctx.next().accept(self)

        return QXQNot(next, ctx.line_number())

    def visitQSpec(self, ctx: QXQSpec):
        loci = [locus.accept(self) for locus in ctx.locus()]
        qty = ctx.qty().accept(self)
        states = [state.accept(self) for state in ctx.states()]

        return QXQSpec(loci, qty, states, ctx.line_number())

    def visitAll(self, ctx: QXAll):
        bind = ctx.bind().accept(self)
        bounds = ctx.bounds().accept(self)
        next = ctx.next().accept(self)

        return QXAll(bind, bounds, next, ctx.line_number())

    def visitSum(self, ctx: QXSum):
        sums = [sumx.accept(self) for sumx in ctx.sums()]
        amp = ctx.amp().accept(self)
        tensor = ctx.kets().accept(self)

        return QXSum(sums, amp, tensor, ctx.line_number())

    def visitTensor(self, ctx: QXTensor):
        kets = [ket.accept(self) for ket in ctx.kets()]
        crange = ctx.range().accept(self) if ctx.range() else None

        return QXTensor(kets, ctx.ID(), crange, ctx.line_number())

    def visitSKet(self, ctx: QXSKet):
        vector = ctx.vector().accept(self)

        return QXSKet(vector, ctx.length(), ctx.negative(), ctx.line_number())

    def visitVKet(self, ctx: QXVKet):
        vector = ctx.vector().accept(self)

        return QXVKet(vector, ctx.line_number())

    def visitOracle(self, ctx: QXOracle):
        bindings = [binding.accept(self) for binding in ctx.bindings()]
        phase = ctx.phase().accept(self)
        kets = [ket.accept(self) for ket in ctx.kets()]

        return QXOracle(bindings, phase, kets, ctx.inverse(), ctx.line_number())

    def visitSingle(self, ctx: QXSingle):
        return QXSingle(ctx.op(), ctx.line_number())

    def visitCon(self, ctx: QXCon):
        crange = ctx.crange().accept(self)
        condition = ctx.condition().accept(self)

        return QXCon(ctx.ID(), condition, crange, ctx.line_number())

    def visitCRange(self, ctx: QXCRange):
        left = ctx.left().accept(self)
        right = ctx.right().accept(self)

        return QXCRange(left, right, ctx.line_number())

    def visitNum(self, ctx: QXNum):
        return QXNum(ctx.num(), ctx.line_number())

    def visitBoolLiteral(self, ctx: QXBoolLiteral):
        return QXBoolLiteral(ctx.value(), ctx.line_number())

    def visitHad(self, ctx: QXHad):
        return QXHad(ctx.state(), ctx.line_number())

    def visitSet(self, ctx: QXSet):
        members = [member.accept(self) for member in ctx.members()]

        return QXSet(members, ctx.line_number())

    def visitQRange(self, ctx: QXQRange):
        index = ctx.index().accept(self)
        crange = ctx.crange().accept(self)

        return QXQRange(ctx.location(), index, crange, ctx.line_number())
