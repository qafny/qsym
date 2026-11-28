import copy
from asts.commons.helpers import substAllVars
from asts.qafny.helpers import sameLocus, subLocusGen, addOneType, subLocus, equalEnv, replaceEnvLoci, substQVar, \
    findQVars, subStrs, compareLocus, compareAExp, addElem, compareType
from asts.qafny.program import QafnyProgramVisitor
from asts.qafny.nodes import *
from asts.qafny.simplification import ArithmeticExpressionsSimplifierProgramGenerator
from asts.qafny.substitutions import VariableIDSubstitutionQafnyProgramGenerator


# collect the types of the quantum array (EN types)
# For each method, we have a map from the function name to three things
# We first have a initial type env, grouping loci together
# This is based on analysis of requires
# Then, we will have a endinng type env, grouping another possible loci
# This is to analyze the ensures
# The third field is a predicate. Each predicate collect the implicit
# rules in the locus type
# for example, if we have a range x[i,j) in a locus, obviously, i <= j
class QafnyTypeCollector(QafnyProgramVisitor):

    def __init__(self, kenv: dict):
        # need st --> state we are dealing with
        self.kenv = kenv  # mapping from function names -> two items,
        # the two items are both maps from variables to kinds
        self.env = dict()
        # mapping from function names -> three items, types
        # the first two items mapping from loci -> types
        # the third item is a list of predicates
        self.tenv = []  # temp pre-env for a method
        self.mkenv = []  # temp post-env for a method
        self.pred = []  # temp predicates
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
                        if ran.ID() in tmp:
                            tmp.remove(ran.ID())
                        else:
                            return []
                elif isinstance(elem.spec(), QXBool):
                    tmvars = findQVars(elem.spec(), vars)
                    # Safely handle if findQVars returned None
                    if tmvars and not subStrs(tmvars, tmp):
                        for tmpelem in tmvars:
                            if tmpelem in tmp:
                                tmp.remove(tmpelem)

        result = []
        for var in tmp:
            v = self.fkenv.get(var).flag()
            locus = [QXQRange(var, QXCRange(QXNum(0), v))]
            ty = TyEn(QXNum(0))  # defaulting to en(0)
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
        self.fkenv = self.kenv.get(self.fvar)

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
        if hasattr(node, 'crange'):  # It's a slice like q[i, j)
            return node.ID(), node.crange().left(), node.crange().right()
        else:  # It's a whole register like q1
            ty = self.fkenv.get(node.ID())
            # Default bounds are 0 to the register's full flag length
            return node.ID(), QXNum(0), ty.flag()

    def _process_spec(self, spec, target_env):
        """Unified method to process Hoare logic specifications."""
        if isinstance(spec, QXQSpec):
            for elem in spec.locus():
                x = str(elem.ID())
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
            left_id, left_start, left_end = self._extract_bounds(spec.left())
            right_id, right_start, right_end = self._extract_bounds(spec.right())

            tyx = self.fkenv.get(left)
            tyy = self.fkenv.get(right)

            if isinstance(tyx, TyQ) and isinstance(tyy, TyQ):
                # Pass the specific environment to findLocus!
                xT = self.findLocus([QXQRange(left_id, QXCRange(left_start, left_end))], target_env)
                yT = self.findLocus([QXQRange(right_id, QXCRange(right_start, right_end))], target_env)

                if xT is None and yT is None:
                    self.errors.append(f"TypeCollector Error: Neither {left} nor {right} found in environment.")
                    return False
                elif xT is None:
                    target_env.append(([QXQRange(left, QXCRange(QXNum(0), tyx.flag()))], yT))  # Tuples fixed
                elif yT is None:
                    target_env.append(([QXQRange(left, QXCRange(QXNum(0), tyx.flag()))], xT))  # Tuples fixed
                else:
                    re = compareType(xT, yT)
                    if re is None:
                        self.errors.append(f"TypeCollector Error: Type mismatch between {left} and {right}.")
                        return False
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
        ty = self.fkenv[0].get(ctx.ID())
        if isinstance(ty, TySingle):
            return ty.type() == "nat"

    def visitNum(self, ctx: QXNum):
        return True

    def get_env(self):
        return self.env

    def get_tenv(self, meth_name: str) -> list[(list[QXQRange], QXQTy, int)]:
        """Returns the requires type environment associated with a particular method name (either str or antlr4.tree.Tree.TerminalNodeImpl)"""
        # if isinstance(meth_name, TerminalNodeImpl):
        #     meth_name = str(meth_name)

        return self.env[meth_name][0]

    def get_mkenv(self, meth_name: str) -> list[(list[QXQRange], QXQTy, int)]:
        """Returns the ensures type environment associated with a particular method name (either str or antlr4.tree.Tree.TerminalNodeImpl)"""
        # if isinstance(method_name, TerminalNodeImpl):
        #     method_name = str(method_name)

        return self.env[meth_name][1]

    def get_preds(self, meth_name: str) -> list[QXComp]:
        return self.env[meth_name][2]


# check the types of the quantum array (nor, Had, EN types)
# for a given index in a function name f, we check the type information at location index in the function
# the type env, is the initial type env getting from TypeCollector, no ending type env is needed.
class QafnyTypeChecker(QafnyProgramVisitor):

    def __init__(self, kenv: dict, tenv: dict, renv: list[(list[QXQRange], QXQTy, int)], counter: int):
        # need st --> state we are deling with
        # kind map from fun vars to kind maps
        # generated from CollectKind
        # self.kenv = kenv
        # type env
        # this is the type env mapping from function names to input and output envs,
        # as well as predicates. These predicates deal with the relations among loci.
        # for example, if we have a locus x[i,j), y[m,n), Obviously, we should have
        # predicates to show that i < j, and m < n. Otherwise, the locus will not make sense.
        # recall that type env is not a map, but a list of pairs
        # first in a pair is a locus (a list of ranges), the second is a quantum type
        # we assume that this is also an input, because the input/output type envs can be generated
        # in TypeCollector
        # self.tenv = tenv
        # current fun name, where we want
        # self.name = f
        # the index for a function name to check
        # self.ind = ind
        # kind env, this is the step kind env inside a function f
        self.kinds = kenv
        # this is the type env generated from TypeCollector
        self.tenv = tenv
        # QXCall(f,...)
        # the checked type env at index
        # the generated type environment.
        self.renv = renv
        self.counter = counter
        self.errors = []

    def get_tenv(self):
        return self.tenv

    def kenv(self):
        return self.kinds

    def renv(self):
        return self.renv

    # Need to deal with assertion
    # assertion might modify locus types
    def visitAssert(self, ctx: QXAssert):
        return ctx.spec().accept(self)

    # It is correct here
    # since KindCollections might only collect
    # variables in the beginning, and in the return clause
    # it will not recall variables inside a function.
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

    def visitQAssign(self, ctx: QXQAssign):
        loc, ty, nenv, num = subLocusGen(ctx.locus(), self.renv)
        #   print("\nrenv in tc", self.renv)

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
        if hasattr(bexp, 'locus'):  # Assuming the base comparison holds a locus
            return bexp.locus()
        return []

    def visitIf(self, ctx: QXIf):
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

    def visitFor(self, ctx: QXFor):
        lbound = ctx.crange().left()
        rbound = ctx.crange().right()

        tmpv = self.renv
        self.kinds.update({ctx.ID(): TySingle("nat")})
        self.renv = []
        for ielem in ctx.inv():
            if isinstance(ielem, QXQSpec):
                self.renv += [(ielem.locus(), ielem.qty(), self.counter)]
                self.counter += 1

        for elem in ctx.stmts():
            re = elem.accept(self)
            if not re:
                return re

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
        kenv = self.kinds.get(x)
        tmpQVars = []
        tmpVars = []
        for i in range(len(kenv.items())):
            var, ty = kenv.items()[i]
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
        ctx.qty().accept(self)
        for elem in ctx.locus():
            elem.accept(self)
        return ctx.state().accept(self)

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
        ctx.left().accept(self)
        ctx.right().accept(self)

    def visitBool(self, ctx: QXComp):
        ctx.left().accept(self)
        ctx.right().accept(self)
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
