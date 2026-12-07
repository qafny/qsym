import copy
from asts.commons.helpers import substAllVars
from asts.qafny.helpers import sameLocus, subLocusGen, addOneType, subLocus, equalEnv, replaceEnvLoci, substQVar, \
    findQVars, subStrs, compareLocus, compareAExp, addElem, compareType
from asts.qafny.program import QafnyProgramVisitor
from asts.qafny.nodes import *
from asts.qafny.simplification import ArithmeticExpressionsSimplifierProgramGenerator
from asts.qafny.substitutions import VariableIDSubstitutionQafnyProgramGenerator











class QafnyTypeCollector(QafnyProgramVisitor):

    def __init__(self, kenv: dict):
        
        self.kenv = kenv  
        
        self.env = dict()
        
        
        
        self.tenv = []  
        self.mkenv = []  
        self.pred = []  
        self.fkenv = None
        self.fvar = ""
        self.errors = []

    def _create_spec_vars(self, conds: list[QXCond], cond_class):
        """Unified method to generate default unconstrained variables."""
        tmp = [var for var, kty in self.fkenv.items() if isinstance(kty, TyQ)]
        vars = tmp.copy()

        for elem in conds:
            if isinstance(elem, cond_class):
                if isinstance(elem.spec(), QXQSpec):
                    for ran in elem.spec().locus():
                        if ran.location() in tmp:
                            tmp.remove(ran.location())
                        else:
                            return []
                elif isinstance(elem.spec(), QXBool):
                    tmvars = findQVars(elem.spec(), vars)
                    
                    if tmvars and not subStrs(tmvars, tmp):
                        for tmpelem in tmvars:
                            if tmpelem in tmp:
                                tmp.remove(tmpelem)

        result = []
        for var in tmp:
            v = self.fkenv.get(var).flag()
            locus = [QXQRange(var, crange=QXCRange(QXNum(0), v))]
            ty = TyEn(QXNum(0))  
            result.append((locus, ty))

        return result

    def findLocus(self, locus: list[QXQRange], target_env):
        for elem, qty in target_env:
            vs = compareLocus(locus, elem)
            if vs == []:
                return qty
        return None

    def visitMethod(self, ctx: QXMethod):
        self.fvar = str(ctx.ID())
        self.tenv = []
        self.mkenv = []
        self.pred = []
        self.fkenv = self.kenv[self.fvar][0]

        self.tenv += self._create_spec_vars(ctx.conds(), QXRequires)
        self.mkenv += self._create_spec_vars(ctx.conds(), QXEnsures)

        for condelem in ctx.conds():
            v = condelem.accept(self)
            if not v:
                return False

        self.env.update({self.fvar: (self.tenv, self.mkenv, self.pred)})

        return True

    def visitProgram(self, ctx: QXProgram):
        for elem in ctx.topLevelStmts():
            v = elem.accept(self)
            if not v:
                return False

        return True

    def _extract_bounds(self, node):
        """Extracts the base ID and bounds from either a full register or a slice."""
        if hasattr(node, 'crange'):  
            return node.ID(), node.crange().left(), node.crange().right()
        else:  
            ty = self.fkenv.get(node.ID())
            
            return node.ID(), QXNum(0), ty.flag()

    def _process_spec(self, spec, target_env):
        """Unified method to process Hoare logic specifications."""
        if isinstance(spec, QXQSpec):
            for elem in spec.locus():
                x = str(elem.location())
                kty = self.fkenv.get(x)
                if not isinstance(kty, TyQ):
                    self.errors.append(f"TypeCollector Error: '{x}' is not a quantum type.")
                    return False

                left = elem.crange().left()
                right = elem.crange().right()

                if not left.accept(self) or not right.accept(self):
                    return False

                if not compareAExp(left, QXNum(0)):
                    addElem((QXComp("<=", QXNum(0), left)), self.pred)
                if not compareAExp(right, kty.flag()):
                    addElem((QXComp("<=", right, kty.flag())), self.pred)
                if not compareAExp(left, right):
                    addElem((QXComp("<=", left, right)), self.pred)

            target_env.append((spec.locus(), spec.qty()))

        if isinstance(spec, QXComp):
            
            
            return True

        return True

    def visitRequires(self, ctx: QXRequires):
        return self._process_spec(ctx.spec(), self.tenv)

    def visitEnsures(self, ctx: QXEnsures):
        return self._process_spec(ctx.spec(), self.mkenv)

    def visitUni(self, ctx: QXUni):
        return ctx.next().accept(self)

    def visitBin(self, ctx: QXBin):
        return ctx.left().accept(self) and ctx.right().accept(self)

    def visitBind(self, ctx: QXBind):
        ty = self.fkenv.get(ctx.ID())
        if isinstance(ty, TySingle):
            return ty.type() == "nat"

    def visitNum(self, ctx: QXNum):
        return True

    def get_env(self):
        return self.env

    def get_tenv(self, meth_name: str) -> list[(list[QXQRange], QXQTy, int)]:
        """Returns the requires type environment associated with a particular method name (either str or antlr4.tree.Tree.TerminalNodeImpl)"""
        
        

        return self.env[meth_name][0]

    def get_mkenv(self, meth_name: str) -> list[(list[QXQRange], QXQTy, int)]:
        """Returns the ensures type environment associated with a particular method name (either str or antlr4.tree.Tree.TerminalNodeImpl)"""
        
        

        return self.env[meth_name][1]

    def get_preds(self, meth_name: str) -> list[QXComp]:
        return self.env[meth_name][2]





class QafnyTypeChecker(QafnyProgramVisitor):

    def __init__(self, kenv: dict, tenv: dict, renv: list[(list[QXQRange], QXQTy, int)], counter: int):
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        self.kinds = kenv
        
        self.tenv = tenv
        
        
        
        self.renv = renv
        self.counter = counter
        self.errors = []

    def visitProgram(self, ctx: QXProgram):
        for elem in ctx.topLevelStmts():
            if elem.accept(self) is not True:
                return False
        return not self.errors

    def visitMethod(self, ctx: QXMethod):
        signature = self.kinds.get(str(ctx.ID()))
        if not isinstance(signature, tuple) or len(signature) != 2:
            self.errors.append(f"TypeChecker Error: Missing signature for {ctx.ID()}.")
            return False

        self.local_kinds = {**signature[0], **signature[1]}

        for cond in ctx.conds():
            if cond.accept(self) is False:
                return False

        for stmt in ctx.stmts():
            if stmt.accept(self) is not True:
                if not self.errors:
                    self.errors.append(
                        f"TypeChecker Error: Could not type-check {type(stmt).__name__}."
                    )
                return False

        return not self.errors

    def get_tenv(self):
        return self.tenv

    def kenv(self):
        return self.kinds

    def renv(self):
        return self.renv

    
    
    def visitAssert(self, ctx: QXAssert):
        return ctx.spec().accept(self)

    
    
    
    
    def visitInit(self, ctx: QXInit):
        y = ctx.binding().ID()
        kv = ctx.binding().type()
        self.kinds.update({y: kv})
        return True

    def visitCast(self, ctx: QXCast):
        ty = ctx.qty()
        if isinstance(ty, TyAA):
            vs = sameLocus(ctx.locus(), self.renv)
            if vs is None:
                return False
            else:
                self.renv = [(ctx.locus(), TyAA(), self.counter)] + vs
                self.counter += 1
                return True

        re = subLocusGen(ctx.locus(), self.renv)
        if re is None:
            return False
        newLoc, newTy, vs, num, = re
        self.renv = vs + [(newLoc, ty, num)]
        return True

    def visitBind(self, ctx: QXBind):
        if ctx.type() is not None:
            ctx.type().accept(self)
        return ctx.ID()

    def visitOracle(self, ctx: QXOracle):
        if len(ctx.bindings()) != 1 or len(ctx.kets()) != 1:
            self.errors.append(
                "TypeChecker Error: Unsupported oracle arity."
            )
            return False

        ket = ctx.kets()[0]

        if not isinstance(ket, QXSKet):
            self.errors.append(
                "TypeChecker Error: Unsupported oracle output ket."
            )
            return False

        self.errors.append(
            "TypeChecker Error: Oracle structure recognized, "
            "but reversibility and register-width preservation "
            "have not been proved."
        )
        return False

    def visitQAssign(self, ctx: QXQAssign):
        if isinstance(ctx.exp(), QXOracle):
            return ctx.exp().accept(self)

        loc, ty, nenv, num = subLocusGen(ctx.locus(), self.renv)
        

        if isinstance(ctx.exp(), QXSingle):
            ty = addOneType(ty)
        if ty is None:
            return False

        self.renv = nenv
        self.renv += [(loc, ty, num)]
        return True

    def visitMeasure(self, ctx: QXMeasure):
        re = subLocus(ctx.locus(), self.renv)
        if re is None:
            return False
        nty, num, nenv = re

        for id in ctx.ids():
            self.kinds.update({id: TySingle("nat")})

        self.renv = [(ctx.locus(), nty, num)] + nenv
        return True

    def visitCAssign(self, ctx: QXCAssign):
        return True

    def _extract_locus_from_bexp(self, bexp):
        """Recursively extracts loci ranges from a quantum boolean expression."""
        if hasattr(bexp, 'left') and hasattr(bexp, 'right'):
            return self._extract_locus_from_bexp(bexp.left()) + self._extract_locus_from_bexp(bexp.right())
        if hasattr(bexp, 'locus'):  
            return bexp.locus()
        return []

    def visitIf(self, ctx: QXIf):

        if isinstance(ctx.bexp(), QXQRange):
            loop = getattr(self, "_active_loop", None)
            control = ctx.bexp()

            if loop is None:
                self.errors.append("TypeChecker Error: Quantum control requires loop context.")
                return False

            lower = loop.crange().left()
            upper = loop.crange().right()
            left = control.crange().left()
            right = control.crange().right()

            valid_bounds = (
                isinstance(lower, QXNum) and lower.num() == 0
                and isinstance(upper, QXBind)
                and isinstance(left, QXBind) and left.ID() == loop.ID()
                and isinstance(right, QXBin) and right.op() == "+"
                and isinstance(right.left(), QXBind)
                and right.left().ID() == loop.ID()
                and isinstance(right.right(), QXNum)
                and right.right().num() == 1
            )

            had_invariant = any(
                isinstance(inv, QXQSpec)
                and isinstance(inv.qty(), TyHad)
                and len(inv.locus()) == 1
                and inv.locus()[0].location() == control.location()
                and isinstance(inv.locus()[0].crange().left(), QXBind)
                and inv.locus()[0].crange().left().ID() == loop.ID()
                and isinstance(inv.locus()[0].crange().right(), QXBind)
                and isinstance(upper, QXBind)
                and inv.locus()[0].crange().right().ID() == upper.ID()
                for inv in loop.inv()
            )

            if not (valid_bounds and had_invariant):
                self.errors.append("TypeChecker Error: Quantum control bounds not established.")
                return False

            saved_env = copy.deepcopy(self.renv)
            saved_counter = self.counter

            try:
                for stmt in ctx.stmts():
                    if stmt.accept(self) is not True:
                        if not self.errors:
                            self.errors.append("TypeChecker Error: Quantum control body failed.")
                        return False

                self.errors.append(
                    "TypeChecker Error: Quantum-controlled state transition is not implemented."
                )
                return False
            finally:
                self.renv = saved_env
                self.counter = saved_counter

        if isinstance(ctx.bexp(), QXBool):
            old_env = self.renv
            for elem in ctx.stmts():
                elem.accept(self)
            if equalEnv(old_env, self.renv):
                return True
            else:
                self.errors.append("TypeChecker Error: Classical IF branch mismatched environment state.")
                return False

        if isinstance(ctx.bexp(), QXQBool):
            test_loci = self._extract_locus_from_bexp(ctx.bexp())
            res = subLocusGen(test_loci, self.renv)
            if res is None:
                self.errors.append("TypeChecker Error: IF condition tests undefined locus.")
                return False

            floc, ty, nenv, num = res
            is_classical = isinstance(ty, TyEn) and ty.flag().num() == 0

            if is_classical:
                for elem in ctx.stmts():
                    if not elem.accept(self): return False
                return True

            else:
                for elem in ctx.stmts():
                    if not elem.accept(self): return False
                self.renv = [(floc, ty, num)] + nenv
            return True

        self.errors.append(
            f"TypeChecker Error: Unsupported IF condition type "
            f"{type(ctx.bexp()).__name__}."
        )
        return False

    def visitFor(self, ctx: QXFor):
        if not ctx.inv():
            self.errors.append(
                "TypeChecker Error: Loop has no invariants; "
                "quantum type environment cannot be established."
            )
            return False

        lbound = ctx.crange().left()
        rbound = ctx.crange().right()

        tmpv = self.renv
        self.kinds.update({ctx.ID(): TySingle("nat")})
        self.renv = []
        for ielem in ctx.inv():
            if isinstance(ielem, QXQSpec):
                self.renv += [(ielem.locus(), ielem.qty(), self.counter)]
                self.counter += 1

        previous_loop = getattr(self, "_active_loop", None)
        self._active_loop = ctx

        try:
            for elem in ctx.stmts():
                if elem.accept(self) is not True:
                    return False
        finally:
            self._active_loop = previous_loop

        tmp1 = copy.deepcopy(self.renv)
        simpler = ArithmeticExpressionsSimplifierProgramGenerator()
        subst1 = VariableIDSubstitutionQafnyProgramGenerator(ctx.ID(), lbound)
        subst2 = VariableIDSubstitutionQafnyProgramGenerator(ctx.ID(), rbound)
        for elem, ty in tmp1:
            elem1 = subst1.visit(elem)
            elem1a = simpler.visit(elem1)
            elem2 = subst2.visit(elem)
            elem2a = simpler.visit(elem2)
            replaceEnvLoci(tmpv, elem1a, elem2a)

        self.renv = tmpv

        return True

    def visitCall(self, ctx: QXCall):
        x = ctx.ID()

        if x == "gcd":
            args = ctx.exps()
            if len(args) != 2:
                self.errors.append("TypeChecker Error: gcd expects two arguments.")
                return False

            for arg in args:
                if isinstance(arg, QXNum):
                    if arg.num() < 0:
                        self.errors.append("TypeChecker Error: gcd expects natural numbers.")
                        return False
                elif isinstance(arg, QXBind):
                    ty = self.local_kinds.get(str(arg.ID()))
                    if not isinstance(ty, TySingle) or ty.type() != "nat":
                        self.errors.append(
                            f"TypeChecker Error: gcd argument {arg.ID()} is not nat."
                        )
                        return False
                else:
                    self.errors.append(
                        f"TypeChecker Error: Unsupported gcd argument {type(arg).__name__}."
                    )
                    return False

            return True

        kenv = self.kinds.get(x)
        if not isinstance(kenv, tuple) or len(kenv) != 2:
            self.errors.append(f"TypeChecker Error: Unknown callable {x}.")
            return False

        kenv = kenv[0]
        if len(ctx.exps()) != len(kenv):
            self.errors.append(f"TypeChecker Error: Incorrect argument count for {x}.")
            return False
        tmpQVars = []
        tmpVars = []
        for i in range(len(kenv)):
            var, ty = list(kenv.items())[i]
            elem = ctx.exps()[i]
            if isinstance(ty, TyQ):
                tmpQVars += [(var, elem)]
            else:
                tmpVars += [(var, elem)]

        substs = []
        for var, elem in tmpVars:
            st = VariableIDSubstitutionQafnyProgramGenerator(var, elem)
            substs += [st]

        endEnv = self.tenv.get(x)[1]

        tmpNewEnv = []

        for loc, ty in endEnv:
            for ran in loc:
                id = substQVar(tmpQVars, ran.ID())
                left = substAllVars(substs, ran.crange().left())
                right = substAllVars(substs, ran.crange().right())
                v = QXQRange(id, QXCRange(left, right))
                tmpNewEnv += [(v, ty)]

        modEnv = self.renv

        for loc, ty in tmpNewEnv:
            vs = subLocusGen(loc, modEnv)
            if vs is None:
                return False

            floc, qty, ret, num = vs
            modEnv = [(floc, ty, self.counter)] + ret
            self.counter += 1

        self.renv = modEnv
        return True

    def visitCNot(self, ctx: QXCNot):
        return ctx.next().accept(self)

    def visitEn(self, ctx: TyEn):
        return ctx.flag().accept(self)

    def visitQSpec(self, ctx: QXQSpec):
        if ctx.qty().accept(self) is False:
            return False

        for elem in ctx.locus():
            if elem.accept(self) is False:
                return False

        for state in ctx.states():
            if state.accept(self) is False:
                return False

        return True

    def visitTensor(self, ctx: QXTensor):
        for elem in ctx.kets():
            elem.accept(self)

    def visitSKet(self, ctx: QXSKet):
        return ctx.vector().accept(self)

    def visitVKet(self, ctx: QXVKet):
        return ctx.vector().accept(self)

    def visitSum(self, ctx: QXSum):
        for elem in ctx.kets():
            elem.accept(self)
        ctx.amp().accept(self)
        for elem in ctx.sums():
            elem.accept(self)

    def visitLogic(self, ctx: QXLogic):
        if ctx.left().accept(self) is False:
            return False
        return ctx.right().accept(self)

    def visitBool(self, ctx: QXComp):
        if ctx.left().accept(self) is False:
            return False
        if ctx.right().accept(self) is False:
            return False
        return ctx.op()

    def visitCon(self, ctx: QXCon):
        ctx.range().accept(self)
        return ctx.ID()

    def visitQIndex(self, ctx: QXQIndex):
        ctx.index().accept(self)
        return ctx.ID()

    def visitQNot(self, ctx: QXQNot):
        return ctx.next().accept(self)

    def visitQComp(self, ctx: QXQComp):
        ctx.left().accept(self)
        ctx.right().accept(self)
        ctx.index().accept(self)

    def visitAll(self, ctx: QXAll):
        ctx.bind().accept(self)
        ctx.next().accept(self)

    def visitBin(self, ctx: QXBin):
        ctx.left().accept(self)
        ctx.right().accept(self)
        return ctx.op()

    def visitUni(self, ctx: QXUni):
        ctx.next().accept(self)
        return ctx.op()
