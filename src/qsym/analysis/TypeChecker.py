#import LocusCollector
from qsym.qafny_ast import Programmer
from qsym.qafny_ast.ProgramVisitor import ProgramVisitor
from .CollectKind import *
from .SimpAExp import SimpAExp
from .SubstAExp import SubstAExp
from qsym.qafny_ast.Programmer import *


class SizeExtractor(ProgramVisitor):
    def __init__(self, target_var: str):
        self.target_var = target_var
        self.found_value = None

    def visitRequires(self, ctx: QXRequires):
        """Visits the Requires clause and passes the expression down the tree."""
        try:
            expr = ctx.spec()
        except AttributeError:
            try:
                expr = ctx.bexp()
            except AttributeError:
                expr = None
                
        if expr:
            expr.accept(self)
        return True

    def visitBool(self, ctx: QXComp):
        """Visits a Comparison node. If it's an exact match for our variable, save the number"""
        if ctx.op() == "==":
            left = ctx.left()
            right = ctx.right()
            
            # Match: nQ == 11
            if type(left).__name__ == "QXBind" and str(left.ID()) == self.target_var:
                if type(right).__name__ == "QXNum":
                    self.found_value = right.num()
                    
            # Match: 11 == nQ
            elif type(right).__name__ == "QXBind" and str(right.ID()) == self.target_var:
                if type(left).__name__ == "QXNum":
                    self.found_value = left.num()
                    
        return True



def compareQRange(q1: QXQRange, q2: QXQRange):
    return (q1.location() == q2.location()
            and compareAExp(q1.crange().left(), q2.crange().left())
            and compareAExp(q1.crange().right(), q2.crange().right()))

def compareRangeLocus(q1: QXQRange, qs: list[QXQRange]):
    vs = []
    for i in range(len(qs)):
        if compareQRange(q1,qs[i]):
            return (vs + (qs[i+1:len(qs)]))
        vs = vs + [qs[i]]
    return None

def compareLocus(q1: list[QXQRange], q2: list[QXQRange]):
    vs = q2
    for elem in q1:
        vs = compareRangeLocus(elem, vs)
        if vs is None:
            return None

    return vs

def compareSubLocus(q1: list[QXQRange], q2: list[(list[QXQRange], QXQTy, int)]):
    vs = []
    for i in q1:
        for loc, qty, num in q2:
            tmpres = compareLocus([i], loc)
            if tmpres == [] or tmpres:
                vs.append((loc, qty, num))
                break
    return vs


def compareSubLocus(
    q1: list[QXQRange], 
    q2: list[tuple[list[QXQRange], QXQTy, int]] 
):
    vs = []
    leftovers = [] #we must track what gets chopped off!
    
    for i in q1:
        req_loc = i
        while isinstance(req_loc, list):
            if len(req_loc) == 0: break
            req_loc = req_loc[0]
            
        for loc, qty, num in q2:
            env_loc = loc
            while isinstance(env_loc, list):
                if len(env_loc) == 0: break
                env_loc = env_loc[0]
            print(f"\n req_loc: {req_loc}, env_loc: {env_loc}")
            if req_loc and env_loc and str(req_loc.location()) == str(env_loc.location()):
                print(f"[DEBUG] Names -> req_name: {req_loc}, env_name: {env_loc}")
                try:
                    req_l = req_loc.crange().left().num()
                    req_r = req_loc.crange().right().num()
                    env_l = env_loc.crange().left().num()
                    env_r = env_loc.crange().right().num()

                    print(f"[DEBUG] Bounds -> Req: [{req_l}:{req_r}], Env: [{env_l}:{env_r}]")
                    
                    if req_l >= env_l and req_r <= env_r:
                        try:
                            exact = QXQRange(location=env_loc.location(), crange=QXCRange(left=QXNum(num=req_l), right=QXNum(num=req_r)))
                        except TypeError:
                            exact = QXQRange(id=env_loc.location(), crange=QXCRange(QXNum(req_l), QXNum(req_r)))
                        
                        vs.append(([exact], qty, num))
                        
                        if req_r < env_r:
                            try:
                                r_left = QXQRange(location=env_loc.location(), crange=QXCRange(left=QXNum(num=req_r), right=QXNum(num=env_r)))
                            except TypeError:
                                r_left = QXQRange(env_loc.location(), QXCRange(QXNum(req_r), QXNum(env_r)))
                            leftovers.append(([r_left], qty, num))
                            
                        if req_l > env_l:
                            try:
                                l_left = QXQRange(location=env_loc.location(), crange=QXCRange(left=QXNum(num=env_l), right=QXNum(num=req_l)))
                            except TypeError:
                                l_left = QXQRange(env_loc.location(), QXCRange(QXNum(env_l), QXNum(req_l)))
                            leftovers.append(([l_left], qty, num))
                        
                        break # Found it, break the inner loop and move to next `i`
                except AttributeError:
                    pass
                    
    # we must return both the exact matches and the leftovers
    return vs, leftovers

def equalLocusEnv(q1: list[QXQRange], qs: list[(list[QXQRange], QXQTy, int)]):
    vs = None
    for elem, ty, num in qs:
        vs = compareLocus(q1, elem)
        if vs is not None:
            return vs
    return vs

def equalEnv(qs1: list[(list[QXQRange], QXQTy,int)], qs2: list[(list[QXQRange], QXQTy, int)]):
    vs = None
    for elem, ty, num in qs1:
        vs = equalLocusEnv(elem, qs2)
        if vs is not None:
            return vs
    return vs


def compareType(ty: QXQTy, ty1: QXQTy = None):
    if ty1 is None:
        return ty

    if isinstance(ty, TyEn) and isinstance(ty1, TyEn):
        if ty.flag().num() < ty1.flag().num():
            return ty1
        else:
            return ty

    return ty


def compareSingle(qs: list[QXQRange], qv: list[QXQRange]):
    if len(qv) != 1:
        return None

    elem = qv[0]
    vs = []
    for i in range(len(qs)):
        v = qs[i]
        if elem.ID() == v.ID():
            if compareAExp(elem.crange().left(), v.crange().left()):
                if compareAExp(elem.crange().right(), v.crange().right()):
                    qv = []
                    vs += (qs[i+1:len(qs)])
                    return (QXQRange(elem.ID(), QXCRange(v.crange().left(), v.crange().right())), vs, qv)
                else:
                    qv = [QXQRange(elem.ID(), QXCRange(v.crange().right(), elem.crange().right()))]
                    vs += (qs[i+1:len(qs)])
                    return (QXQRange(elem.ID(), QXCRange(v.crange().left(), v.crange().right())), vs, qv)
        vs += [v]

    return None


# def subLocusGen(q: list[QXQRange], qs: list[tuple[list[QXQRange], QXQTy, int]]):
#     rev = []
#     floc = []
#     type = None
#     for i in range(len(qs)):
#         elem, qty, num = qs[i]
#         if isinstance(qty, TyEn):
#             vs = compareLocus(q, elem)
#             if vs is None:
#                 rev.append((elem, qty, num))
#             elif vs == []:
#                 floc += elem
#                 found_type = compareType(qty, found_type)
#                 rev += qs[i+1:]
#                 return (floc, found_type, rev, num)
#             else:
#                 q = vs
#                 floc += elem
#                 found_type = compareType(qty, found_type)

#     if len(floc) > 0 and len(q) == 0:
#         return floc, found_type, rev, -1
        
#     return None

def get_bound_val(node):
    """Recursively unpacks AST nodes into concrete integers or symbolic strings."""
    try:
        return node.num()
    except AttributeError:
        pass
    try:
        return str(node.ID()) # <-- Note the capital ID() based on your previous compareAExp!
    except AttributeError:
        pass
    try:
        left = get_bound_val(node.left())
        right = get_bound_val(node.right())
        op = str(node.op())
        return f"({left}{op}{right})"
    except AttributeError:
        pass
    return str(node)

def subLocusGen(q: list, qs: list):
    """
    Finds a target locus using conservative over-approximation (Type Tainting).
    If 'q' is a subset of an environment array, it extracts the whole array to be tainted.
    """
    rev = []
    floc = []
    found_type = None
    
    # --- PHASE 1: Read Requested Gate ---
    req_loc = q if isinstance(q, list) and len(q) > 0 else q
    if not req_loc: return None

        
    req_name = req_loc[0].location()
    req_l = get_bound_val(req_loc[0].crange().left())
    req_r = get_bound_val(req_loc[0].crange().right())

    # --- PHASE 2: Scan the Environment ---
    matched_index = -1
    
    for i in range(len(qs)):
        elem_list, qty, num = qs[i]
        env_loc = elem_list if isinstance(elem_list, list) and len(elem_list) > 0 else elem_list
            
        if not env_loc: 
            rev.append((elem_list, qty, num))
            continue
            
        env_name = env_loc[0].location()
        
        # If it's the correct register (e.g., 'q' == 'q')
        if str(req_name) == str(env_name):
            env_l = get_bound_val(env_loc[0].crange().left())
            env_r = get_bound_val(env_loc[0].crange().right())
            
            is_subset = False
            
            # THE TAINTING DECISION: Is it a subset?
            if isinstance(req_l, int) and isinstance(env_l, int) and isinstance(req_r, int) and isinstance(env_r, int):
                # Concrete Math
                if req_l >= env_l and req_r <= env_r:
                    is_subset = True
            else:
                # Symbolic Math ('k'). Dafny proves actual bounds later.
                is_subset = True 
                
            if is_subset:
                # JACKPOT! Grab the *entire* environment array to taint it.
                floc += elem_list 
                found_type = compareType(qty, found_type)
                matched_index = i
                break 
                
        # Not a match, keep it safely in the environment
        rev.append((elem_list, qty, num))

    # --- PHASE 3: Return the Whole Array ---
    if matched_index != -1:
        rev += qs[matched_index + 1:]
        return (floc, found_type, rev, num)
        
    return None

def subLocus(q: list[QXQRange] , qs: list[tuple[list[QXQRange], QXQTy, int]]):
    
    qsf = []
    for i in range(len(qs)):
        elem, ty, num = qs[i]
        vs = subRangeLoci(q, elem)
        if vs is None:
            qsf = qsf + [qs[i]]
        elif vs == []:
            qsf = qsf + qs[i+1:len(qs)]
            return (ty, num, qsf)
        else:
            qsf += [(vs, ty, num)] + qs[i+1:len(qs)]
            return (ty, num, qsf)

    return None

# def addOneType(ty : QXQTy):
#     if isinstance(ty, TyEn):
#         return TyEn(QXNum(ty.flag().num() + 1))
#     return None

#TODO
def transition_type(gate_name: str, current_ty: QXQTy):
    
    if current_ty is None:
        return None

    # rank remains unchanged
    if gate_name in ['X', 'Y', 'Z']:
        return current_ty

    # superposition introduced
    if gate_name in ['H', 'QFT']:
        if isinstance(current_ty, TyEn):
            current_rank = current_ty.flag().num()
            # rank 0 -> 1
            if current_rank == 0:
                return TyEn(QXNum(1))
            # if it's already in a superposition or entangled state, applying another H 
            # might change the basis, but it doesn't arbitrarily increase the tensor rank
            # we need to think about if we want to optimize here or somewhere else
            return current_ty

    # if it's an unknown gate, return the current type safely
    return current_ty

def sameLocus(q: list[QXQRange], qs : list[(list[QXQRange], QXQTy, int)]):
    for i in range(len(qs)):
        elem, qty, num = qs[i]
        vs = compareLocus(q, elem)
        if vs == []:
            vs += (qs[i+1:len(qs)])
            return vs
        elif vs is None:
            vs += [qs[i]]
        else:
            return None

def subRangeLocus(elem: QXQRange, qs: list[QXQRange]):
    vs = []
    for i in range(len(qs)):
        v = qs[i]
        if elem.ID() == v.ID():
            if compareAExp(elem.crange().left(), v.crange().left()):
                if compareAExp(elem.crange().right(), v.crange().right()):
                    vs += (qs[i + 1:len(qs)])
                    return vs
                else:
                    vs += [QXQRange(elem.ID(), QXCRange(v.crange().right(), elem.crange().right()))] + (qs[i + 1:len(qs)])
                    return vs
        vs = vs + [qs[i]]
    return None

def subRangeLoci(q: list[QXQRange], qs: list[QXQRange]):
    for elem in q:
        qs = subRangeLocus(elem, qs)
        if qs is None:
            return None
    return qs

def subLocus(q: list[QXQRange] , qs: list[(list[QXQRange], QXQTy, int)]):
    qsf = []
    rty = None
    for i in range(len(qs)):
        elem, ty, num = qs[i]
        vs = subRangeLoci(q, elem)
        if vs is None:
            qsf = qsf + [qs[i]]
        elif vs == []:
            qsf = qsf + qs[i+1:len(qs)]
            if isinstance(ty, TyHad):
                rty = TyEn(QXNum(1))
            else:
                rty = ty
            return (rty, num, qsf)
        else:
            qsf += [(vs,ty, num)] + qs[i+1:len(qs)]
            if isinstance(ty, TyHad):
                rty = TyEn(QXNum(1))
            else:
                rty = ty
            return (rty, num, qsf)

    return None

def addOneType(ty : QXQTy):
    if isinstance(ty, TyEn):
        return TyEn(QXNum(ty.flag().num()+1))
    if isinstance(ty, TyNor):
        return TyHad()
    return None

def replaceLocus(t: list[QXQRange], r1: QXQRange, r2: QXQRange):
    tmp = []
    for elem in t:
        if compareQRange(elem, r1):
            tmp += [r2]
        else:
            tmp += [elem]
    return tmp

def replaceLoci(t: list[QXQRange], r1: list[QXQRange], r2: list[QXQRange]):
    vs = zip(r1, r2)
    for v1,v2 in vs:
        t = replaceLocus(t, v1, v2)
    return t

def replaceEnvLoci(tenv: list[(list[QXQRange],QXQTy, int)], l1: list[QXQRange], l2: list[QXQRange]):
    tmp = []
    for elem,ty,num in tenv:
        vs = compareLocus(elem, l1)
        if vs is None:
            tmp += [(elem,ty, num)]
        else:
            tmp += [replaceLoci(elem, l1, l2)]
    return tmp

def substQVar(l:list[(str,QXAExp)], v:str):

    for name, elem in l:
        if name == v and isinstance(elem, QXBind):
            return elem.ID()
    return v

def substAllVars(l:list[SubstAExp], v:QXAExp):

    for st in l:
        v = st.visit(v)

    return v

# check the types of the quantum array (nor, Had, EN types)
# for a given index in a function name f, we check the type information at location index in the function
# the type env, is the initial type env getting from TypeCollector, no ending type env is needed.
class TypeChecker(ProgramVisitor):
    def __init__(self, kenv: dict, tenv: dict, renv:list[(list[QXQRange], QXQTy, int)], counter : int):
        # need st --> state we are deling with
        #kind map from fun vars to kind maps
        #generated from CollectKind
        #self.kenv = kenv
        #type env
        #this is the type env mapping from function names to input and output envs,
        #as well as predicates. These predicates deal with the relations among loci.
        #for example, if we have a locus x[i,j), y[m,n), Obviously, we should have
        #predicates to show that i < j, and m < n. Otherwise, the locus will not make sense.
        #recall that type env is not a map, but a list of pairs
        # first in a pair is a locus (a list of ranges), the second is a quantum type
        #we assume that this is also an input, because the input/output type envs can be generated
        #in TypeCollector
        #self.tenv = tenv
        #current fun name, where we want
        #self.name = f
        #the index for a function name to check
        #self.ind = ind
        #kind env, this is the step kind env inside a function f
        self.kinds = kenv
        # this is the type env generated from TypeCollector
        self.tenv = tenv
        #QXCall(f,...)
        #the checked type env at index
        #the generated type environment.
        self.renv = renv
        self.counter = counter
        self.errors = []

    def kenv(self):
        return self.kinds

    def renv(self):
        return self.renv
    
    def visitMethod(self, ctx: QXMethod):
        func_name = str(ctx.ID())
        self.renv = []
        
        for binding in ctx.bindings():
            if isinstance(binding.type(), TyQ):
                var_name = str(binding.ID())
                size_exp = binding.type().flag()
                
                # Check if the size is symbolic (a variable)
                if type(size_exp).__name__ == "QXBind":
                    symbolic_var_name = str(size_exp.ID()) 
                    
                    extractor = SizeExtractor(symbolic_var_name)
                    for cond in ctx.conds():
                        if type(cond).__name__ == "QXRequires":
                            extractor.visitRequires(cond)
                            
                    # 3. If we found a match, apply the non-destructive substitution
                    if extractor.found_value is not None:
                        try:
                            concrete_num = QXNum(num=extractor.found_value)
                        except TypeError:
                            concrete_num = QXNum(extractor.found_value)
                            
                        # Substitute our dynamic variable with the concrete number
                        substituter = SubstAExp(symbolic_var_name, concrete_num)
                        size_exp = substituter.visit(size_exp)
                # -------------------------------------
                
                # Instantiate the local typechecker environment safely
                try:
                    zero_num = QXNum(num=0)
                except TypeError:
                    zero_num = QXNum(0)
                    
                try:
                    c_range = QXCRange(left=zero_num, right=size_exp)
                except TypeError:
                    c_range = QXCRange(zero_num, size_exp)
                    
                try:
                    q_range = QXQRange(location=var_name, crange=c_range)
                except TypeError:
                    q_range = QXQRange(id=var_name, crange=c_range)

                locus = [q_range]
                qty = TyEn(QXNum(num=0) if 'num' in QXNum.__init__.__code__.co_varnames else QXNum(0)) 
                
                self.renv.append((locus, qty, self.counter))
                self.counter += 1
                
        # Step through the statements
        for stmt in ctx.stmts():
            if not stmt.accept(self):
                self.errors.append(f"TypeChecker Error: Statement failed verification in '{func_name}'.")
                return False
                
        return True

    #Need to deal with assertion
    #assertion might modify locus types
    def visitAssert(self, ctx: QXAssert):
        return ctx.spec().accept(self)

    #It is correct here
    #since KindCollections might only collect
    #variables in the beginning, and in the return clause
    #it will not recall variables inside a function.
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
        newLoc, newTy, vs , num, = re
        self.renv = vs + [(newLoc, ty, num)]
        return True

    def visitBind(self, ctx: QXBind):
        if ctx.type() is not None:
            ctx.type().accept(self)
        return ctx.ID()

    def visitQAssign(self, ctx: QXQAssign):
        print("\nrenv in tc", ctx.locus(), self.renv)
        match_result = subLocusGen(ctx.locus(), self.renv)
        if match_result is None:
            print(f"[Type Error] Invalid quantum memory access: {ctx.locus()}")
            return False
        
        loc, ty, nenv, num = match_result
        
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
            self.kinds.update({id:TySingle("nat")})

        self.renv = [(ctx.locus(), nty, num)]+nenv
        return True

    def visitCAssign(self, ctx: QXCAssign):
        return True
    
    def _extract_locus_from_bexp(self, bexp):
        """Recursively extracts loci ranges from a quantum boolean expression."""
        if hasattr(bexp, 'left') and hasattr(bexp, 'right'):
            return self._extract_locus_from_bexp(bexp.left()) + self._extract_locus_from_bexp(bexp.right())
        if hasattr(bexp, 'locus'): # Assuming the base comparison holds a locus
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
                self.renv = [(floc,ty, num)] + nenv
            return True

    def visitFor(self, ctx: QXFor):
        lbound = ctx.crange().left()
        rbound = ctx.crange().right()

        tmpv = self.renv
        self.kinds.update({ctx.ID():TySingle("nat")})
        self.renv = []
        for ielem in ctx.inv():
            if isinstance(ielem, QXQSpec):
                self.renv += [(ielem.locus(),ielem.qty(), self.counter)]
                self.counter += 1

        for elem in ctx.stmts():
            re = elem.accept(self)
            if not re:
                return re

        tmp1 = deepcopy(self.renv)
        simpler = SimpAExp()
        subst1 = SubstAExp(ctx.ID(), lbound)
        subst2 = SubstAExp(ctx.ID(), rbound)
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
                tmpQVars += [(var,elem)]
            else:
                tmpVars += [(var,elem)]

        substs = []
        for var,elem in tmpVars:
            st = SubstAExp(var, elem)
            substs += [st]

        endEnv = self.tenv.get(x)[1]

        tmpNewEnv = []

        for loc, ty in endEnv:
            for ran in loc:
                id = substQVar(tmpQVars, ran.ID())
                left = substAllVars(substs, ran.crange().left())
                right = substAllVars(substs, ran.crange().right())
                v = QXQRange(id, QXCRange(left, right))
                tmpNewEnv += [(v,ty)]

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
