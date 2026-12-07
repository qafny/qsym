from parsers.qafny.ExpVisitor import *
from parsers.qafny.ExpParser import *
from asts.qafny.nodes import *
from parsers.qafny.utils import *


class QafnyProgramTransformer(ExpVisitor):

    def attachContext(self, node: QXTop, antlr_node: antlr4.ParserRuleContext):
        node.setLine(antlr_node.start.line)
        node.setCol(antlr_node.start.column)
        node.setRange((antlr_node.start.start, antlr_node.stop.stop))
        return node

    
    def visitProgram(self, ctx: ExpParser.ProgramContext):
        i = 0
        topLevelStmts = []
        while ctx.topLevel(i) is not None:
            topLevelStmts.append(self.visitTopLevel(ctx.topLevel(i)))
            i = i + 1
        return QXProgram(topLevelStmts, line_number=ctx.start.line)

    
    
    def visitTopLevel(self, ctx: ExpParser.TopLevelContext):
        if ctx.TInclude() is not None:
            
            path = ctx.TInclude().getText().removeprefix('include ')
            return QXInclude(path, line_number=ctx.start.line)
        else:
            return self.visitChildren(ctx)

    
    def visitMethod(self, ctx: ExpParser.MethodContext):
        bindings = self.visitBindings(ctx.bindings())
        if ctx.Axiom() is not None:
            axiom = True
        else:
            axiom = False
        returns = self.visitReturna(ctx.returna())
        conds = self.visitConds(ctx.conds())
        if not axiom:
            stmts = self.visitStmts(ctx.stmts())
        else:
            stmts = []
        return QXMethod(ctx.ID(), axiom, bindings, returns, conds, stmts, line_number=ctx.start.line)

    
    def visitFunction(self, ctx: ExpParser.FunctionContext):
        bindings = self.visitBindings(ctx.bindings())
        if ctx.Axiom() is not None:
            axiom = True
        else:
            axiom = False
        return_type = self.visitTypeT(ctx.typeT())
        body =  None
        if ctx.arithExpr() is not None:
            body = self.visitArithExpr(ctx.arithExpr())
        elif ctx.qspec() is not None:
            body = self.visitQspec(ctx.qspec())
        else:
            raise ValueError("[UNREACHABLE] Function body should either be an arithExpr or a qspec.")
        
        return QXFunction(ctx.ID(), axiom, bindings, return_type, body, line_number=ctx.start.line)

    
    def visitLemma(self, ctx: ExpParser.LemmaContext):
        bindings = self.visitBindings(ctx.bindings())
        if ctx.Axiom() is not None:
            axiom = True
        else:
            axiom = False
        conds = self.visitConds(ctx.conds())
        return QXLemma(ctx.ID(), axiom, bindings, conds, line_number=ctx.start.line)

    
    def visitPredicate(self, ctx: ExpParser.PredicateContext):
        bindings = self.visitBindings(ctx.bindings())
        arith_expr = self.visitArithExpr(ctx.arithExpr())
        return QXPredicate(ctx.ID(), bindings, arith_expr, line_number=ctx.start.line)

    
    def visitReturna(self, ctx: ExpParser.ReturnaContext):
        if ctx is None:
            return []
        return self.visitBindings(ctx.bindings())

    
    def visitConds(self, ctx: ExpParser.CondsContext):
        if ctx is None:
            return None
        conds = []

        
        i = 0
        while ctx.spec(i) is not None:
            top = self.visitReen(ctx.reen(i))
            spec = self.visitSpec(ctx.spec(i))
            if top == 'requires':
                conds.append(QXRequires(spec, line_number=ctx.start.line))
            elif top == 'ensures':
                conds.append(QXEnsures(spec, line_number=ctx.start.line))

            i = i + 1

        
        for a_exp in ctx.arithExpr():
            conds.append(QXDecreases(self.visitArithExpr(a_exp), line_number=ctx.start.line))
 
        return conds

    
    def visitReen(self, ctx: ExpParser.ReenContext):
        if ctx.Requires() is not None:
            return "requires"
        if ctx.Ensures() is not None:
            return "ensures"

    
    def visitLoopConds(self, ctx: ExpParser.LoopCondsContext):
        conditions = []

        i = 0
        while ctx.spec(i) is not None:
            conditions.append(QXInvariant(self.visitSpec(ctx.spec(i)), line_number=ctx.start.line))
            i += 1

        i = 0
        while ctx.arithExpr(i) is not None:
            conditions.append(QXDecreases(self.visitArithExpr(ctx.arithExpr(i)), line_number=ctx.start.line))
            i += 1

        i = 0
        while ctx.locus(i) is not None:
            conditions.append(QXSeparates(self.visitLocus(ctx.locus(i)), line_number=ctx.start.line))
            i += 1

        return conditions

    
    def visitStmts(self, ctx: ExpParser.StmtsContext):
        if ctx is None:
            return None
        i = 0
        tmp = []
        while(ctx.stmt(i) is not None):
            tmp = tmp + self.visitStmt(ctx.stmt(i))
            i = i + 1
        return tmp

    
    def visitStmt(self, ctx: ExpParser.StmtContext):
        if ctx.asserting() is not None:
            return [self.visitAsserting(ctx.asserting())]
        elif ctx.casting() is not None:
            return [self.visitCasting(ctx.casting())]
        elif ctx.varcreate() is not None:
            return self.visitVarcreate(ctx.varcreate())
        elif ctx.assigning() is not None:
            return [self.visitAssigning(ctx.assigning())]
        elif ctx.qassign() is not None:
            return [self.visitQassign(ctx.qassign())]
        elif ctx.qcreate() is not None:
            return [self.visitQcreate(ctx.qcreate())]
        elif ctx.measure() is not None:
            return self.visitMeasure(ctx.measure())
        elif ctx.measureAbort() is not None:
            return self.visitMeasureAbort(ctx.measureAbort())
        elif ctx.ifexp() is not None:
            return [self.visitIfexp(ctx.ifexp())]
        elif ctx.forexp() is not None:
            return [self.visitForexp(ctx.forexp())]
        elif ctx.whileexp() is not None:
            return [self.visitWhileexp(ctx.whileexp())]
        elif ctx.fcall() is not None:
            return [self.visitFcallStmt(ctx.fcall())]
        elif ctx.returnStmt() is not None:
            return [self.visitReturnStmt(ctx.returnStmt())]
        elif ctx.breakStmt() is not None:
            return [self.visitBreakStmt(ctx.breakStmt())]
        else:
            raise ValueError("[UNREACHABLE] Unreachable branch in visitStmt.")
        
    
    def visitFcallStmt(self, ctx: ExpParser.FcallContext):
        
        inverse = False
        if ctx.getChild(1) is not None and ctx.getChild(1).getText() == '^{-1}':
            inverse = True
        return QXCallstmt(ctx.ID(), self.visitArithExprsOrKets(ctx.arithExprsOrKets()), inverse, line_number=ctx.start.line)

    
    def visitSpec(self, ctx: ExpParser.SpecContext):
        if ctx.qunspec() is not None:
            return self.visitQunspec(ctx.qunspec())
        elif ctx.logicImply() is not None:
            return self.visitLogicImply(ctx.logicImply())
        elif ctx.chainBExp() is not None:
            return self.visitChainBExp(ctx.chainBExp())

    
    def visitBexp(self, ctx: ExpParser.BexpContext):
        if ctx is None:
            return None
        
        if ctx.qbool() is not None:
            return self.visitQbool(ctx.qbool())
        elif ctx.logicExpr() is not None:
            return self.visitLogicExpr(ctx.logicExpr())
        elif ctx.ID() is not None:
            return QXBind(ctx.ID(), line_number=ctx.start.line)
        elif ctx.boolLiteral() is not None:
            return self.visitBoolLiteral(ctx.boolLiteral())
        else:
            raise ValueError("[UNREACHABLE] Unreachable branch in bexp.")

    
    def visitQbool(self, ctx: ExpParser.QboolContext):
        if ctx.qbool() is not None:
            v = self.visitQbool(ctx.qbool())
            return QXQNot(v, ctx,line_number=ctx.start.line)
        if ctx.idindex() is not None:
            left = self.visitArithExpr(ctx.arithExpr(0))
            right = self.visitArithExpr(ctx.arithExpr(1))
            op = self.visitComOp(ctx.comOp())
            index = self.visitIdindex(ctx.idindex())
            return QXQComp(op, left, right, index, line_number=ctx.start.line)
        if ctx.locus() is not None:
            raise NotImplementedError("Using loci in qbools is not currently implemented.")
        return self.visitQrange(ctx.qrange())

    
    def visitLogicImply(self, ctx: ExpParser.LogicImplyContext):
        if ctx.logicImply() is not None:
            v2 = self.visitLogicImply(ctx.logicImply())
            v1 = self.visitAllspec(ctx.allspec())
            return QXLogic("==>", v1, v2, line_number=ctx.start.line)
        elif ctx.qunspec() is not None:
            return self.visitQunspec(ctx.qunspec())
        else:
            return self.visitAllspec(ctx.allspec())

    
    def visitAllspec(self, ctx: ExpParser.AllspecContext):
        if ctx.chainBExp() is not None:
            bind = self.visitTypeOptionalBinding(ctx.typeOptionalBinding())
            bounds = self.visitChainBExp(ctx.chainBExp())
            imply = self.visitLogicImply(ctx.logicImply())
            return QXAll(bind, bounds, imply, line_number=ctx.start.line)
        elif ctx.crange() is not None:
            bind = self.visitTypeOptionalBinding(ctx.typeOptionalBinding())
            crange = self.visitCrange(ctx.crange())
            imply = self.visitLogicImply(ctx.logicImply())

            
            bounds = QXComp("<=", crange.left(), QXComp("<", QXBind(bind.ID()), crange.right()), ctx.crange(),line_number=ctx.start.line)

            return QXAll(bind, bounds, imply, ctx,line_number=ctx.start.line)
        else:
            return self.visitLogicExpr(ctx.logicExpr())

    
    def visitLogicExpr(self, ctx: ExpParser.LogicExprContext):
        if len(ctx.logicExpr()) > 0:
            
            if ctx.getChild(0).getText() == 'not':
                return QXCNot(self.visitLogicExpr(ctx.logicExpr(0)), line_number=ctx.start.line)
            return QXLogic(ctx.getChild(1), self.visitLogicExpr(ctx.logicExpr(0)), self.visitLogicExpr(ctx.logicExpr(1)))
        elif ctx.chainBExp() is not None:
            return self.visitChainBExp(ctx.chainBExp())
        elif ctx.logicInExpr() is not None:
            return self.visitLogicInExpr(ctx.logicInExpr())
        elif ctx.qunspec() is not None:
            return self.visitQunspec(ctx.qunspec())
        elif ctx.arithExpr() is not None:
            return self.visitArithExpr(ctx.arithExpr())
        else:
            raise ValueError("[UNREACHABLE] Unreachable branch in visitLogicExpr(...)")

    
    def visitChainBExp(self, ctx: ExpParser.ChainBExpContext):
        i = 0
        va = []
        op = []
        while ctx.arithExprWithSum(i):
            va.append(self.visitArithExprWithSum(ctx.arithExprWithSum(i)))
            i += 1
        i = 0
        while ctx.comOp(i):
            op.append(self.visitComOp(ctx.comOp(i)))
            i += 1
        
        result = va[0]
        for i in range(len(op)):
            result = QXComp(op[i], result, va[i+1], line_number=ctx.start.line)
        return result

    
    def visitLogicInExpr(self, ctx: ExpParser.LogicInExprContext):
        
        return QXBin('∈', self.visitArithExpr(ctx.arithExpr(0)), self.visitArithExpr(ctx.arithExpr(1)), line_number=ctx.start.line)

    
    def visitComOp(self, ctx: ExpParser.ComOpContext):
        '''Converts parsed comparison operators to their string representations.'''
        if ctx.EQ() is not None:
            return "=="
        if ctx.NE() is not None:
            return "!="
        if ctx.GE() is not None:
            return ">="
        if ctx.LE() is not None:
            return "<="
        if ctx.LT() is not None:
            return "<"
        if ctx.GT() is not None:
            return ">"

    
    def visitQtypeCreate(self, ctx: ExpParser.QtypeCreateContext):
        '''Returns a tuple of the type and an array of the specs'''
        type = self.visitQty(ctx.qty())
        qspecs = [self.visitQspec(qspec) for qspec in ctx.qspec()]
        
        if ctx.arithExpr() is not None:
            amplitude = self.visitArithExpr(ctx.arithExpr())
            for i, qspec in enumerate(qspecs):
                if isinstance(qspec, QXTensor):
                    
                    
                    if qspec.amp() is not None:
                        qspecs[i] = QXTensor(qspec.kets(), qspec.ID(), qspec.range(), QXBin('*', amplitude, qspec.amp()), line_number=ctx.start.line)
                    else:
                        qspecs[i] = QXTensor(qspec.kets(), qspec.ID(), qspec.range(), amplitude, line_number=ctx.start.line)
                elif isinstance(qspec, QXSum):
                    
                    qspecs[i] = QXSum(qspec.sums(), QXBin('*', amplitude, qspec.amp(), line_number=ctx.start.line), qspec.kets(), qspec.condition(), line_number=ctx.start.line) 
                else:
                    raise ValueError(f"[UNREACHABLE] All qspecs are expected to be either a QXTensor or a QXSum, but a {type(qspec)} was found!")
        return (type, qspecs)

    
    def visitQunspec(self, ctx: ExpParser.QunspecContext):
        i = 0
        parts = len(ctx.locus())
        
        
        locus = []
        qty = None
        states = []
        while ctx.locus(i) is not None:
            locus += self.visitLocus(ctx.locus(i))

            qty, new_states = self.visitQtypeCreate(ctx.qtypeCreate(i))

            if parts > 1 and not isinstance(qty, TyEn):
                
                print("Error: q-bit strings must be entangled in order to use the tensor in qunspecs.")
                pass

            
            if len(states) == 0:
                states = new_states
            else:
                old_states = states.copy()
                states.clear()
                for j in range(len(old_states)):
                    for k in range(len(new_states)):
                        states.append(self.mergeStates(ctx.start.line, old_states[j], new_states[k]))

            i += 1

        return QXQSpec(locus, qty, states, line_number=ctx.start.line)

    def mergeStates(self, line_number, *args):
        '''
        Merges any number of specifications together
        This is based on the fact that
        assert { q[0, n), p[0, n) : En ↦ ∑ c ∈ [0, 2^n) . ∑ k ∈ [0, 2^n) . 1 / sqrt(2^n) * ω (k * a, 2^n) |c, k⟩ };
        and
        assert { q[0, n) : En ↦ ∑ c ∈ [0, 2^n) . |c⟩ ⊗ p[0, n) : En ↦ ∑ k ∈ [0, 2^n) . 1 / sqrt(2^n) * ω (k * a, 2^n) |k⟩ };
        are similar.
        '''
        
        spec = None
        for next in args:
            if spec is None:
                spec = next
            elif isinstance(spec, QXSum) and isinstance(next, QXSum):
                
                sums = spec.sums() + next.sums()
                
                amplitude = spec.amp()
                if amplitude is not None:
                    if next.amplitude() is not None:
                        amplitude = QXBin("*", amplitude, next.amp(), line_number=line_number) 
                else:
                    amplitude = next.amp()
                
                kets = spec.kets() + next.kets() 

                
                condition = spec.condition()
                if condition is not None and next.condition() is not None:
                    condition = QXLogic('&&', condition, next.condition(), line_number=line_number) 
                else:
                    condition = next.condition()
                spec = QXSum(sums, amplitude, kets, condition, line_number=line_number) 
            elif isinstance(spec, QXTensor) and isinstance(next, QXTensor):
                
                raise NotImplementedError("Combining two tensors")
            else:
                
                raise NotImplementedError("Combing a tensor and a sum")

        return spec

    
    def visitQspec(self, ctx: ExpParser.QspecContext):
        if ctx.tensorall() is not None:
            return self.visitTensorall(ctx.tensorall())
        if ctx.manyketpart() is not None:
            if ctx.arithExpr() is not None:
                return QXTensor(self.visitManyketpart(ctx.manyketpart()), None, self.visitArithExpr(ctx.arithExpr()), line_number=ctx.start.line)
            else:
                return QXTensor(self.visitManyketpart(ctx.manyketpart()), line_number=ctx.start.line)
        if ctx.sumspec() is not None:
            return self.visitSumspec(ctx.sumspec())

    
    def visitPartspec(self, ctx: ExpParser.PartspecContext):
        
        if len(ctx.arithExpr()) == 4:
            
            num = ctx.arithExpr(0).accept(self)
            fname = ctx.arithExpr(1).accept(self)
            true = ctx.arithExpr(2).accept(self)
            false = ctx.arithExpr(3).accept(self)
            return QXPart(num, fname, true, false, line_number=ctx.start.line)
        elif len(ctx.partpred()) == 2:
            
            size = self.visitArithExpr(ctx.arithExpr(0))
            true_predicate = self.visitPartpred(ctx.partpred(0))
            false_predicate = self.visitPartpred(ctx.partpred(1))
            return QXPartWithPredicates(size, true_predicate, false_predicate, line_number=ctx.start.line)
        elif ctx.boolLiteral() is not None:
            
            boolLit = self.visitBoolLiteral(ctx.boolLiteral())
            amplitude = self.visitArithExpr(ctx.arithExpr(0))
            return QXPartGroup(ctx.ID(), boolLit, amplitude, line_number=ctx.start.line)
        elif len(ctx.arithExpr()) == 2:
            
            predicate = self.visitArithExpr(ctx.arithExpr(0))
            amplitude = self.visitArithExpr(ctx.arithExpr(1))
            return QXPartLambda(predicate, amplitude, line_number=ctx.start.line)
        elif ctx.partsections() is not None:
            
            return QXPartWithSections(self.visitPartsections(ctx.partsections()), line_number=ctx.start.line)
        else:
            raise ValueError("Unreachable code block in visitPartspec(...).\nOriginal syntax: " + ctx.getText())

    
    def visitPartpred(self, ctx: ExpParser.PartpredContext):
        amplitude = self.visitArithExpr(ctx.amplitude)
        predicate = self.visitBexp(ctx.pred)
        return QXPartPredicate(amplitude, predicate, line_number=ctx.start.line)

    
    def visitPartsection(self, ctx: ExpParser.PartsectionContext):
        amplitude = self.visitArithExpr(ctx.amplitude)
        ket = self.visitKet(ctx.ket())
        predicate = self.visitFcall(ctx.pred)
        return QXPartsection(amplitude, ket, predicate, line_number=ctx.start.line)

    
    def visitPartsections(self, ctx: ExpParser.PartsectionsContext):
        return [self.visitPartsection(part_section) for part_section in ctx.partsection()]

    
    def visitTensorall(self, ctx: ExpParser.TensorallContext):
        v = None
        if ctx.crange() is not None:
            v = self.visitCrange(ctx.crange())
        return QXTensor(self.visitManyket(ctx.manyket()), ctx.ID(), v, line_number=ctx.start.line)

    
    def visitSumspec(self, ctx: ExpParser.SumspecContext):
        def extract_condition(expr: QXAExp):
            '''Returns a tuple of the conditon and the fixed amplitude expression.'''
            
            
            
            
            
            if isinstance(expr, QXBin):
                
                if expr.op() == '*':
                    
                    condition = None
                    tree = expr
                    if isinstance(expr.left(), QXBExp):
                        
                        condition = expr.left()
                        tree = expr.right()

                    if isinstance(expr.right(), QXBExp):
                        
                        if condition is not None:
                            
                            condition = QXLogic('&&', expr.left(), expr.right(), line_number=ctx.start.line)
                            tree = QXNum(1, line_number=ctx.start.line)
                        else:
                            condition = expr.right()
                            tree = expr.left()

                    if condition is None:
                        
                        left_condition, left_tree = extract_condition(expr.left())
                        right_condition, right_tree = extract_condition(expr.right())
                        if left_condition is not None or right_condition is not None:
                            
                            tree = QXBin('*', left_tree, right_tree, line_number=ctx.start.line)

                            if left_condition is not None and right_condition is not None:
                                
                                condition = QXLogic('&&', left_condition, right_condition, line_number=ctx.start.line)
                            else:
                                
                                condition = left_condition if left_condition is not None else right_condition
                            
                    else:
                        
                        tree_condition, tree = extract_condition(tree)
                        if tree_condition is not None:
                            
                            condition = QXLogic('&&', condition, tree_condition, line_number=ctx.start.line)

                    return (condition, tree)

                    left_cond = extract_condition(expr.left())
                    right_cond = extract_condition(expr.right())
                    cond = None
                    if left_cond is not None and right_cond is not None:
                        
                        cond = QXLogic('&&', left_cond, right_cond)
                    else:
                        
                        cond = left_cond if left_cond is not None else right_cond

                    return cond
                elif expr.op() == '/':
                    
                    if isinstance(expr.left(), QXBExp):
                        
                        return expr.left(), QXBin('/', QXNum(1, line_number=ctx.start.line), expr.right(), line_number=ctx.start.line)
                    else:
                        condition, left_expr = extract_condition(expr.left())
                        
                        if condition is not None:
                            return (condition, QXBin('/', left_expr, expr.right(), line_number=ctx.start.line))
                        else:
                            return (None, expr)
                else:
                    
                    return (None, expr)
            else:
                
                return (None, expr)


        if ctx.maySum() is not None:
            
            this_sum = self.visitMaySum(ctx.maySum())
            amp = None
        
            if ctx.manyketpart() is not None:
                if ctx.arithExpr() is not None:
                    amp = self.visitArithExpr(ctx.arithExpr())
                    
                    condition, amp = extract_condition(amp)
                    kets = QXTensor(self.visitManyketpart(ctx.manyketpart()))
                    return QXSum([this_sum], amp, kets, line_number=ctx.start.line)
            
            if hasattr(ctx, "tensorall") and ctx.tensorall() is not None:
                if ctx.arithExpr() is not None:
                    amp = self.visitArithExpr(ctx.arithExpr())
                kets = self.visitTensorall(ctx.tensorall())
                return QXSum([this_sum], amp, kets, line_number=ctx.start.line)
            if ctx.sumspec() is not None:
                if ctx.arithExpr() is not None:
                    amp = self.visitArithExpr(ctx.arithExpr())
                next_sum = self.visitSumspec(ctx.sumspec())
                sums = [this_sum] + next_sum.sums()
                            
                if amp is not None:
                    amp = QXBin('*', amp, next_sum.amp(), line_number=ctx.start.line)
                else:
                    amp = next_sum.amp()
                return QXSum(sums, amp, next_sum.kets(), line_number=ctx.start.line)
        
        if ctx.sumspec() is not None:
            return self.visitSumspec(ctx.sumspec())

    
    def visitMaySum(self, ctx: ExpParser.MaySumContext):
        return QXCon(ctx.ID(), self.visitCrange(ctx.crange()), self.visitBexp(ctx.bexp()), line_number=ctx.start.line)

    
    def visitAsserting(self, ctx: ExpParser.AssertingContext):
        return QXAssert(self.visitSpec(ctx.spec()), line_number=ctx.start.line)

    
    def visitCasting(self, ctx: ExpParser.CastingContext):
        qty = self.visitQty(ctx.qty())
        locus = self.visitLocus(ctx.locus())
        return QXCast(qty, locus, line_number=ctx.start.line)

    
    def visitVarcreate(self, ctx: ExpParser.VarcreateContext):
        
        stmts = []

        bindings = []
        if ctx.bindings() is not None:
            bindings = self.visitBindings(ctx.bindings())
        elif ctx.typeOptionalBindings() is not None:
            bindings = self.visitTypeOptionalBindings(ctx.typeOptionalBindings())

        for binding in bindings:
            stmts.append(QXInit(binding, line_number=ctx.start.line))

        if ctx.arithExpr() is not None:
            value = self.visitArithExpr(ctx.arithExpr())
            stmts.append(QXCAssign(bindings, value, line_number=ctx.start.line))

        return stmts

    
    def visitAssigning(self, ctx: ExpParser.AssigningContext):
        return QXCAssign(self.visitIdindices(ctx.idindices()), self.visitArithExpr(ctx.arithExpr()),line_number=ctx.start.line)

    
    def visitIds(self, ctx: ExpParser.IdsContext):
        i = 0
        tmp = []
        while ctx.ID(i) is not None:
            tmp.append(ctx.ID(i))
            i = i + 1
        return tmp

    
    def visitIdindices(self, ctx: ExpParser.IdindicesContext):
        
        transformed = []

        i = 0
        while ctx.getChild(i) is not None:
            child = ctx.getChild(i)

            if isinstance(child, antlr4.tree.Tree.TerminalNodeImpl) and child.getText() != ',': 
                
                transformed.append(QXBind(child))
            elif isinstance(child, ExpParser.IdindexContext):
                transformed.append(self.visitIdindex(child))

            i += 1

        return transformed

    
    def visitQassign(self, ctx: ExpParser.QassignContext):
        
        location = None
        if ctx.locus() is not None:
            location = self.visitLocus(ctx.locus())
        else:
            location = QXBind(ctx.ID(), line_number=ctx.start.line)
        exp = self.visitExpr(ctx.expr())
        return QXQAssign(location, exp, line_number=ctx.start.line)

    
    def visitQcreate(self, ctx: ExpParser.QcreateContext):
        qrange = self.visitQrange(ctx.qrange())
        size = self.visitArithExpr(ctx.arithExpr())
        return QXQCreate(qrange, size, line_number=ctx.start.line)

    
    def visitMeasure(self, ctx: ExpParser.MeasureContext):
        stmts = [] 

        assign_to = self.visitIdindices(ctx.idindices())
        
        
        if ctx.getChild(0).getText() == 'var':
            
            for i in range(0, len(assign_to)):
                if not isinstance(assign_to[i], QXQIndex):
                    
                    type = None
                    if i + 1 < len(assign_to):
                        type = TySingle('nat')  
                    elif i + 1 == len(assign_to):
                        type = TySingle('real')  
                    else:
                        raise ValueError('UNREACHABLE')

                    bind = QXBind(assign_to[i].ID(), type, assign_to[i])
                    stmts.append(QXInit(bind, assign_to[i])) 

        
        locus = self.visitLocus(ctx.locus())

        restrict = None
        if ctx.arithExpr() is not None:
            restrict = self.visitArithExpr(ctx.arithExpr())
        
        stmts.append(QXMeasure(assign_to, locus, restrict, line_number=ctx.start.line))
        return stmts

    
    def visitMeasureAbort(self, ctx: ExpParser.MeasureAbortContext):
        stmts = [] 
        assign_to = self.visitIdindices(ctx.idindices())

        
        if ctx.getChild(0).getText() == 'var':
            
            for i in range(0, len(assign_to)):
                if not isinstance(assign_to[i], QXQIndex):
                    
                    type = None
                    if i + 1 < len(assign_to):
                        type = TySingle('nat')  
                    elif i + 1 == len(assign_to):
                        type = TySingle('real')  
                    else:
                        raise ValueError('UNREACHABLE')

                    bind = QXBind(assign_to[i].ID(), type, assign_to[i])
                    stmts.append(QXInit(bind, assign_to[i])) 

        locus = self.visitLocus(ctx.locus())

        restrict = None
        if ctx.arithExpr() is not None:
            restrict = self.visitArithExpr(ctx.arithExpr())

        stmts.append(QXMeasureAbort(assign_to, locus, restrict, line_number=ctx.start.line))
        return stmts

    
    def visitReturnStmt(self, ctx: ExpParser.ReturnStmtContext):
        return QXReturn([QXBind(id) for id in self.visitIds(ctx.ids())], line_number=ctx.start.line)

    
    def visitBreakStmt(self, ctx: ExpParser.BreakStmtContext):
        return QXBreak(line_number=ctx.start.line)

    
    def visitIfexp(self, ctx: ExpParser.IfexpContext):
        bexp = self.visitBexp(ctx.bexp())
        stmts = self.visitStmts(ctx.stmts(0))
        else_stmts = self.visitStmts(ctx.stmts(1))

        return QXIf(bexp, stmts, else_stmts, line_number=ctx.start.line)

    
    def visitCifexp(self, ctx: ExpParser.CifexpContext):
        b = self.visitBexp(ctx.bexp())
        l = self.visitArithExpr(ctx.arithExpr(0))
        r = self.visitArithExpr(ctx.arithExpr(1))
        return QXIfExp(b, l, r, line_number=ctx.start.line)

    
    def visitManyketpart(self, ctx: ExpParser.ManyketpartContext):
        
        kets = []

        i = 0
        while ctx.getChild(i) is not None:
            child = ctx.getChild(i)

            if child.getText() not in ['(', ',', ')']:
                converted_child = child.accept(self) if not isinstance(child, antlr4.tree.Tree.TerminalNodeImpl) else QXBind(child)
                if isinstance(converted_child, list):
                    kets += converted_child
                else:
                    kets.append(converted_child)

            i += 1

        return kets

    
    def visitForexp(self, ctx: ExpParser.ForexpContext):
        id = ctx.ID()
        crange = self.visitCrange(ctx.crange())
        inv = self.visitLoopConds(ctx.loopConds())
        body = self.visitStmts(ctx.stmts())
        if ctx.bexp() is not None:
            control = self.visitBexp(ctx.bexp())
            
            body = [QXIf(control, body, None, line_number=ctx.start.line)]
        return QXFor(id, crange, inv, body, line_number=ctx.start.line)

    
    def visitWhileexp(self, ctx: ExpParser.WhileexpContext):
        bexp = self.visitBexp(ctx.bexp())
        invs = self.visitLoopConds(ctx.loopConds())
        stmts = self.visitStmts(ctx.stmts())

        return QXWhile(bexp, invs, stmts, ctx,line_number=ctx.start.line)

    def visitFcallStmt(self, ctx: ExpParser.FcallContext):
        
        inverse = False
        if ctx.getChild(1) is not None and ctx.getChild(1).getText() == '^{-1}':
            inverse = True
        return QXCallStmt(ctx.ID(), self.visitArithExprsOrKets(ctx.arithExprsOrKets()), inverse, line_number=ctx.start.line)    
    
    
    def visitFcall(self, ctx: ExpParser.FcallContext):
        
        inverse = False
        if ctx.getChild(1) is not None and ctx.getChild(1).getText() == '^{-1}':
            inverse = True
        return QXCall(ctx.ID(), self.visitArithExprsOrKets(ctx.arithExprsOrKets()), inverse, line_number=ctx.start.line)

    
    def visitArithExprsOrKets(self, ctx: ExpParser.ArithExprsOrKetsContext):
        tmp = []
        i = 0
        while ctx.getChild(i) is not None:
            child = ctx.getChild(i)
            if isinstance(child, ExpParser.ArithExprContext):
                tmp.append(self.visitArithExpr(child))
            elif isinstance(child, ExpParser.KetContext):
                tmp += self.visitKet(child)
            else:
                if child.getText() != ',':
                    raise ValueError(f'Non arith expression or ket found in arithExprOrKets: "{child.getText()}"')
            i = i + 1
        return tmp

    
    def visitArithExprWithSum(self, ctx: ExpParser.ArithExprWithSumContext) -> QXAExp:
        if len(ctx.arithExprWithSum()) == 2:
            
            op = None
            if ctx.exponentialOp() is not None:
                op = self.visitExponentialOp(ctx.exponentialOp())
            elif ctx.multiplicativeOp() is not None:
                op = self.visitMultiplicativeOp(ctx.multiplicativeOp())
            elif ctx.additiveOp() is not None:
                op = self.visitAdditiveOp(ctx.additiveOp())

            left = self.visitArithExprWithSum(ctx.arithExprWithSum(0))
            right = self.visitArithExprWithSum(ctx.arithExprWithSum(1))
            return QXBin(op, left, right, line_number=ctx.start.line)
        elif ctx.maySum() is not None:
            summation = self.visitMaySum(ctx.maySum())
            aexp = self.visitArithExprWithSum(ctx.arithExprWithSum(0))
            return QXSumAExp(summation, aexp, line_number=ctx.start.line)
        elif len(ctx.arithExprWithSum()) == 1:
            
            return self.visitArithExprWithSum(ctx.arithExprWithSum(0))
        elif ctx.arithAtomic() is not None:
            return self.visitArithAtomic(ctx.arithAtomic())
        else:
            raise ValueError("[UNREACHABLE] Impossible branch detected in arithExprWithSum")

    
    def visitArithExpr(self, ctx: ExpParser.ArithExprContext):
        if ctx.cifexp() is not None:
            return self.visitCifexp(ctx.cifexp())
        elif len(ctx.arithExpr()) == 2:
            
            op = None
            if ctx.exponentialOp() is not None:
                op = self.visitExponentialOp(ctx.exponentialOp())
            elif ctx.multiplicativeOp() is not None:
                op = self.visitMultiplicativeOp(ctx.multiplicativeOp())
            elif ctx.additiveOp() is not None:
                op = self.visitAdditiveOp(ctx.additiveOp())
            else:
                raise ValueError("[UNREACHABLE] Impossible operation detected in an arithExpr.")

            v1 = self.visitArithExpr(ctx.arithExpr(0))
            v2 = self.visitArithExpr(ctx.arithExpr(1))
            return QXBin(op, v1, v2, line_number=ctx.start.line)
        elif ctx.arithAtomic() is not None:
            return self.visitArithAtomic(ctx.arithAtomic())
        else:
            raise ValueError("[UNREACHABLE] Impossible alternative in an arithExpr.")

    
    def visitArithAtomic(self, ctx: ExpParser.ArithAtomicContext):
        if ctx.numexp() is not None:
            return self.visitNumexp(ctx.numexp())
        elif ctx.ID() is not None:
            return QXBind(ctx.ID(), line_number=ctx.start.line)
        elif ctx.TSub() is not None:
            return QXNegation(self.visitArithAtomic(ctx.arithAtomic()), line_number=ctx.start.line)
        elif ctx.boolLiteral() is not None:
            return self.visitBoolLiteral(ctx.boolLiteral())
        elif ctx.arithExpr() is not None:
            return self.visitArithExpr(ctx.arithExpr())
        elif ctx.logicExpr() is not None:
            return self.visitLogicExpr(ctx.logicExpr())
        elif ctx.fcall() is not None:
            return self.visitFcall(ctx.fcall())
        elif ctx.absExpr() is not None:
            return self.visitAbsExpr(ctx.absExpr())
        elif ctx.sinExpr() is not None:
            return self.visitSinExpr(ctx.sinExpr())
        elif ctx.cosExpr() is not None:
            return self.visitCosExpr(ctx.cosExpr())
        elif ctx.sqrtExpr() is not None:
            return self.visitSqrtExpr(ctx.sqrtExpr())
        elif ctx.omegaExpr() is not None:
            return self.visitOmegaExpr(ctx.omegaExpr())
        elif ctx.rotExpr() is not None:
            return self.visitRotExpr(ctx.rotExpr())
        elif ctx.notExpr() is not None:
            return self.visitNotExpr(ctx.notExpr())
        elif ctx.setInstance() is not None:
            return self.visitSetInstance(ctx.setInstance())
        elif ctx.qrange() is not None:
            return self.visitQrange(ctx.qrange())
        elif ctx.ketCallExpr() is not None:
            return self.visitKetCallExpr(ctx.ketCallExpr())
        elif ctx.memberAccess() is not None:
            return self.visitMemberAccess(ctx.memberAccess())
        else:
            raise ValueError("[UNREACHABLE] Unreachable branch for arithAtomic")

    def visitUniCall(self, ctx: Union[ExpParser.SinExprContext, ExpParser.CosExprContext, ExpParser.SqrtExprContext]):
        '''Since the syntax of sin, cos and sqrt expressions is similar, they can all be handled by this function'''
        fname = None
        if isinstance(ctx, ExpParser.SinExprContext):
            fname = 'sin'
        elif isinstance(ctx, ExpParser.CosExprContext):
            fname = 'cos'
        elif isinstance(ctx, ExpParser.SqrtExprContext):
            fname = 'sqrt'

        
        if ctx.arithAtomic() is not None:
            return QXUni(fname, self.visitArithAtomic(ctx.arithAtomic()), line_number=ctx.start.line)
        elif ctx.arithExpr() is not None:
            
            if ctx.numexp() is not None:
                fcall = QXBin("^", sin_expr, QXNum(int(ctx.numexp().getText())), line_number=ctx.start.line)
            else:
                
                fcall = QXUni(fname, self.visitArithExpr(ctx.arithExpr()), line_number=ctx.start.line)
            return fcall

    
    def visitSinExpr(self, ctx: ExpParser.SinExprContext):
        return self.visitUniCall(ctx)

    
    def visitCosExpr(self, ctx: ExpParser.CosExprContext):
        return self.visitUniCall(ctx)

    
    def visitSqrtExpr(self, ctx: ExpParser.SqrtExprContext):
        return self.visitUniCall(ctx)

    
    def visitNotExpr(self, ctx: ExpParser.NotExprContext):
        return QXUni("not", self.visitArithExpr(ctx.arithExpr()), line_number=ctx.start.line)

    
    def visitAbsExpr(self, ctx: ExpParser.AbsExprContext):
        return QXUni("abs", self.visitArithExpr(ctx.arithExpr()), line_number=ctx.start.line)

    
    def visitOmegaExpr(self, ctx: ExpParser.OmegaExprContext):
        params = []
        for param in ctx.arithExpr():
            params.append(self.visitArithExpr(param))
        return QXCall("omega", params, line_number=ctx.start.line)

    
    def visitRotExpr(self, ctx:ExpParser.RotExprContext):
        return QXUni("rot", self.visitArithExpr(ctx.arithExpr()), line_number=ctx.start.line)

    
    def visitKetCallExpr(self, ctx: ExpParser.KetCallExprContext):
        return QXUni("ket", self.visitArithExpr(ctx.arithExpr()), line_number=ctx.start.line)

    
    def visitSetInstance(self, ctx: ExpParser.SetInstanceContext):
        aexps = []
        for untransformed_aexp in ctx.arithExpr():
            aexps.append(self.visitArithExpr(untransformed_aexp))
        return QXSet(aexps, line_number=ctx.start.line)

    
    def visitMemberAccess(self, ctx:ExpParser.MemberAccessContext):
        return QXMemberAccess([str(id) for id in ctx.ID()], line_number=ctx.start.line)

    
    def visitExpr(self, ctx: ExpParser.ExprContext):
        if ctx.SHad() is not None:
            return QXSingle("H", line_number=ctx.start.line)
        if ctx.SNot() is not None:
            return QXSingle("X", line_number=ctx.start.line)
        if ctx.SQFT() is not None:
            return QXSingle("QFT", line_number=ctx.start.line)
        if ctx.RQFT() is not None:
            return QXSingle("RQFT", line_number=ctx.start.line)
        if ctx.lambdaT() is not None:
            return self.visitLambdaT(ctx.lambdaT())
        if ctx.dis() is not None:
            return self.visitDis(ctx.dis())
        if ctx.ID() is not None:
            
            return QXBind(ctx.ID(), line_number=ctx.start.line)

    def genKet(self, ids: [antlr4.tree.Tree.TerminalNodeImpl]):
        tmp = []
        for elem in ids:
            tmp.append(QXVKet(QXBind(elem)))
        return tmp

    
    def visitLambdaT(self, ctx: ExpParser.LambdaTContext):
        
        bindings = None
        if ctx.ids():
            bindings = [QXBind(id, line_number=ctx.start.line) for id in self.visitIds(ctx.ids())] 
        elif ctx.bindings():
            bindings = self.visitBindings(ctx.bindings())
        else:
            raise ValueError("Expected Lambda expression to have either bindings to ids.\nText: " + ctx.getText())

        
        inverse = False
        if ctx.getChild(1) is not None and ctx.getChild(1).getText() == '^{-1}':
            inverse = True

        

        amplitude_expr = QXCall('omega', [QXNum(0), QXNum(1)], line_number=ctx.start.line)
        if ctx.omegaExpr() is not None:
            amplitude_expr = self.visitOmegaExpr(ctx.omegaExpr())
        elif ctx.rotExpr() is not None:
            amplitude_expr = self.visitRotExpr(ctx.rotExpr())

        if ctx.manyket() is None:
            ids = [bind.ID() for bind in bindings]
            kets = self.genKet(ids)
        else:
            kets = self.visitManyket(ctx.manyket())

        return QXOracle(bindings, amplitude_expr, kets, inverse, line_number=ctx.start.line)

    
    def visitDis(self, ctx: ExpParser.DisContext):
        gate = self.visitExpr(ctx.expr())   
        function = self.visitArithExpr(ctx.arithExpr(0))
        amplitude = self.visitArithExpr(ctx.arithExpr(1))
        return QXCall('dis', [gate, function, amplitude], line_number=ctx.start.line)   

    
    def visitManyket(self, ctx: ExpParser.ManyketContext):
        kets = []
        i = 0
        while ctx.ket(i) is not None:
            kets += self.visitKet(ctx.ket(i))
            i = i + 1
        return kets

    
    def visitKet(self, ctx: ExpParser.KetContext):
        
        if len(ctx.qstate()) > 0:
            kets = []

            
            is_negative = (ctx.getChild(0).getText() == '-')
            for qstate in ctx.qstate():
                kets.append(QXSKet(self.visitQstate(qstate), length=1, negative=is_negative, line_number=ctx.start.line))
            return kets
        elif ctx.arithAtomic() is not None:
            return [QXVKet(self.visitArithAtomic(ctx.arithAtomic()), line_number=ctx.start.line)]

    
    def visitKetsum(self, ctx: ExpParser.KetsumContext):
        return QXSumAExp(self.visitMaySum(ctx.maySum()), self.visitArithExpr(ctx.arithExpr()), line_number=ctx.start.line)

    
    def visitQstate(self, ctx: ExpParser.QstateContext):
        if ctx.arithExpr() is not None:
            return self.visitArithExpr(ctx.arithExpr())
        elif ctx.additiveOp() is not None:
            return QXHad(self.visitAdditiveOp(ctx.additiveOp()), line_number=ctx.start.line)
        elif ctx.ketsum() is not None:
            return self.visitKetsum(ctx.ketsum())
        else:
            raise ValueError("QState: impossible branch detected.")

    
    def visitBindings(self, ctx: ExpParser.BindingsContext):
        i = 0
        tmp = []
        while ctx.binding(i) is not None:
            tmp.append(self.visitBinding(ctx.binding(i)))
            i = i + 1
        return tmp

    
    def visitBinding(self, ctx: ExpParser.BindingContext):
        id = ctx.ID()
        t = self.visitTypeT(ctx.typeT())
        return QXBind(id, t, line_number=ctx.start.line)

    
    def visitTypeOptionalBindings(self, ctx: ExpParser.TypeOptionalBindingsContext):
        return [self.visitTypeOptionalBinding(type_optional_binding) for type_optional_binding in ctx.typeOptionalBinding()]

    
    def visitTypeOptionalBinding(self, ctx: ExpParser.TypeOptionalBindingContext):
        type = self.visitTypeT(ctx.typeT())
        return QXBind(ctx.ID(), type,  line_number=ctx.start.line)

    
    def visitLocus(self, ctx: ExpParser.LocusContext):
        i = 0
        tmp = []
        while ctx.qrange(i) is not None:
            x = self.visitQrange(ctx.qrange(i))
            if isinstance(x, list):
                tmp.extend(x)
            else:
                tmp.append(x)
            i = i + 1
        return tmp

    
    def visitCrange(self, ctx: ExpParser.CrangeContext):
        return QXCRange(self.visitArithExpr(ctx.arithExpr(0)), self.visitArithExpr(ctx.arithExpr(1)),  line_number=ctx.start.line)

    
    def visitIndex(self, ctx: ExpParser.IndexContext):
        return self.visitArithExpr(ctx.arithExpr())

    
    def visitIdindex(self, ctx: ExpParser.IdindexContext):
        return QXQIndex(ctx.ID(), self.visitIndex(ctx.index()),  line_number=ctx.start.line)

    
    def visitQrange(self, ctx: ExpParser.QrangeContext):
        location = None
        if ctx.ID() is not None:
            location = str(ctx.ID())
        elif ctx.fcall() is not None:
            location = self.visitFcall(ctx.fcall())
        else:
            raise ValueError("Qranges must operate on either an identifier or a function call")

        index = self.visitIndex(ctx.index()) if ctx.index() is not None else None
        crange = self.visitCrange(ctx.crange()) if ctx.crange() is not None else None

        if index is not None and crange is None:
            
            
            
            
            if isinstance(index, QXNum):
                crange = QXCRange(index, QXNum(index.num() + 1, line_number=ctx.start.line), line_number=ctx.start.line)
            elif isinstance(index, QXBin) and index.op() in ['+', '-'] and isinstance(index.right(), QXNum):
                next_num = None
                if index.op() == '+':
                    next_num = index.right().num() + 1
                elif index.op() == '-':
                    next_num = -index.right().num() + 1
                if next_num != 0:
                    op = '+' if next_num > 0 else '-'
                    crange = QXCRange(index, QXBin(op, index.left(), QXNum(abs(next_num),line_number=ctx.start.line),line_number=ctx.start.line), line_number=ctx.start.line)
                else:
                    
                    crange = QXCRange(index, index.left(),line_number=ctx.start.line)
            else:
                crange = QXCRange(index, QXBin("+", index, QXNum(1),line_number=ctx.start.line), line_number=ctx.start.line)

            index = None

        return QXQRange(location, index, crange,  line_number=ctx.start.line)

    
    def visitNumexp(self, ctx: ExpParser.NumexpContext):
        return QXNum(str_to_num(ctx.getText()),  line_number=ctx.start.line)

    
    def visitTypeT(self, ctx: ExpParser.TypeTContext):
        if not ctx:
            return None

        if ctx.typeT() is not None:
            
            types = [self.visitBaseTy(type) for type in ctx.baseTy()]
            return TyFun(types, self.visitTypeT(ctx.typeT()),  line_number=ctx.start.line)

        
        return self.visitBaseTy(ctx.baseTy(0))

    
    def visitBaseTy(self, ctx: ExpParser.BaseTyContext):
        if isinstance(ctx, list):
            return self.visitBaseTy(ctx[0])
        if isinstance(ctx, ExpParser.NaturalTypeContext):
            return TySingle("nat", line_number=ctx.start.line)
        elif isinstance(ctx, ExpParser.RealTypeContext):
            return TySingle("real", line_number=ctx.start.line)
        elif isinstance(ctx, ExpParser.IntTypeContext):
            return TySingle("int", line_number=ctx.start.line)
        elif isinstance(ctx, ExpParser.BoolTypeContext):
            return TySingle("bool", line_number=ctx.start.line)
        elif isinstance(ctx, ExpParser.BitVectorTypeContext):
            return TySingle(ctx.TBV().getText(), line_number=ctx.start.line)
        elif isinstance(ctx, ExpParser.DynamicArrayTypeContext):
            return TyArray(ctx.baseTy().accept(self), None, line_number=ctx.start.line)
        elif isinstance(ctx, ExpParser.SetTypeContext):
            return TySet(ctx.baseTy().accept(self), line_number=ctx.start.line)
        elif isinstance(ctx, ExpParser.ArrayTypeContext):
            return TyArray(ctx.baseTy().accept(self), None, line_number=ctx.start.line)
        elif isinstance(ctx, ExpParser.ArrayWithSizeTypeContext):
            ty = ctx.baseTy().accept(self)
            v = ctx.arithExpr().accept(self)
            return TyArray(ty, v, line_number=ctx.start.line)
        elif isinstance(ctx, ExpParser.QBitStringTypeContext):
            return TyQ(self.visitArithExpr(ctx.arithExpr()), line_number=ctx.start.line)
        else:
            token_text = ctx.getText().strip()
            line = ctx.start.line
            col = ctx.start.column
            ctx_type = ctx.__class__.__name__

            raise ValueError(
                f"[ERROR] Unknown base type '{token_text}' at line {line}:{col} "
                f"(context: {ctx_type}). "
                f"Add support for this type in visitBaseTy()."
            )


    
    def visitNaturalType(self, ctx:ExpParser.NaturalTypeContext):
        return TySingle("nat", line_number=ctx.start.line)

    
    def visitRealType(self, ctx:ExpParser.RealTypeContext):
        return TySingle("real", line_number=ctx.start.line)

    
    def visitIntType(self, ctx:ExpParser.IntTypeContext):
        return TySingle("int", line_number=ctx.start.line)

    
    def visitBoolType(self, ctx:ExpParser.BoolTypeContext):
        return TySingle("bool", line_number=ctx.start.line)

    
    def visitBitVectorType(self, ctx:ExpParser.BitVectorTypeContext):
        return TySingle(ctx.TBV().getText(), line_number=ctx.start.line)

    
    def visitDynamicArrayType(self, ctx:ExpParser.DynamicArrayTypeContext):
        return TyArray(ctx.baseTy().accept(self), None, ctx,line_number=ctx.start.line)

    
    def visitArrayType(self, ctx:ExpParser.ArrayTypeContext):
        return TyArray(ctx.baseTy().accept(self), None, ctx,line_number=ctx.start.line)

    
    def visitSetType(self, ctx:ExpParser.SetTypeContext):
        return TySet(ctx.baseTy().accept(self), ctx,line_number=ctx.start.line)

    
    def visitArrayWithSizeType(self, ctx:ExpParser.ArrayWithSizeTypeContext):
        ty = ctx.baseTy().accept(self)
        v = ctx.arithExpr().accept(self)
        return TyArray(ty, v, ctx,line_number=ctx.start.line)

    
    def visitQBitStringType(self, ctx:ExpParser.QBitStringTypeContext):
        return TyQ(self.visitArithExpr(ctx.arithExpr()), ctx,line_number=ctx.start.line)

    
    def visitQty(self, ctx: ExpParser.QtyContext):
        if ctx.Nor() is not None:
            return TyNor(line_number=ctx.start.line)
        if ctx.Had() is not None:
            return TyHad(line_number=ctx.start.line)
        if ctx.En() is not None:
            if ctx.arithExpr() is not None:
                return TyEn(self.visitArithExpr(ctx.arithExpr()), line_number=ctx.start.line)
            return TyEn(QXNum(1, line_number=ctx.start.line), line_number=ctx.start.line)
        if ctx.aaType() is not None:
            return self.visitAaType(ctx.aaType())

    
    def visitAaType(self, ctx: ExpParser.AaTypeContext):
        if ctx.qrange() is not None:
            return TyAA(self.visitQrange(ctx.qrange()), line_number=ctx.start.line)
        return TyAA(parser_context=ctx, line_number=ctx.start.line)

    
    def visitAdditiveOp(self, ctx: ExpParser.AdditiveOpContext):
        return ctx.getText()

    
    def visitMultiplicativeOp(self, ctx: ExpParser.MultiplicativeOpContext):
        return ctx.getText()

    
    def visitExponentialOp(self, ctx:ExpParser.ExponentialOpContext):
        return ctx.getText()

    
    def visitBoolLiteral(self, ctx: ExpParser.BoolLiteralContext):
        if ctx.getText() == 'true' or ctx.getText() == 'True':
            return QXBoolLiteral(True, line_number=ctx.start.line)
        elif ctx.getText() == 'false' or ctx.getText() == 'False':
            return QXBoolLiteral(False, line_number=ctx.start.line)
        else:
            raise ValueError(f'Failed to parse: {ctx.getText()} into a boolean.')