from qsym.qafny_ast import Programmer
from qsym.qafny_ast.ProgramVisitor import ProgramVisitor
from copy import deepcopy

from qsym.qafny_ast.Programmer import *


"""
When collecting 'kinds' (i.e. base types), the scope matters.
Things that "push" scope:
 * functions
 * loops
 * sums (QXSum)
 * lambdas/oracle functions
A more advanced kind collector should track the variables for each scope in a nested manner (i,e func_a@loop0@sum_xyz), but we are only tracking the variables for the top-level function
"""

def compareAExp(a1: QXAExp, a2: QXAExp):
    if a1 is None and a2 is None:
        return True
    if a1 is None or a2 is None:
        return False
    if isinstance(a1, QXBind) and isinstance(a2, QXBind):
        return str(a1.ID()) == str(a2.ID()) and compareType(a1.type(), a2.type())
    if isinstance(a1, QXQIndex) and isinstance(a2, QXQIndex):
        return str(a1.ID()) == str(a2.ID()) and compareAExp(a1.index(), a2.index())
    if isinstance(a1, QXBin) and isinstance(a2, QXBin):
        return a1.op() == a2.op() and compareAExp(a1.left(), a2.left()) and compareAExp(a1.right(), a2.right())
    if isinstance(a1, QXUni) and isinstance(a2, QXUni):
        return a1.op() == a2.op() and compareAExp(a1.next(), a2.next())
    if isinstance(a1, QXNum) and isinstance(a2, QXNum):
        return a1.num() == a2.num()
    return False


def compareType(t1: QXType, t2: QXType):
    if t1 is None and t2 is None:
        return True
    if t1 is None or t2 is None:
        return False
    if isinstance(t1, TySingle) and isinstance(t2, TySingle):
        return t1.type() == t2.type()
    if isinstance(t1, TyQ) and isinstance(t2, TyQ):
        return compareAExp(t1.flag(), t2.flag())
    return False

# Collects the types of parameters to methods
class CollectKind(ProgramVisitor):
    """Implements a kind collector through the visitor pattern.
    The kenv is stored in env and can be retrieved through `get_kenv()`
    The visitor method returns a boolean indicating 
    """

    def __init__(self):
        # need st --> state we are deling with
        # form a map from a method variable to two maps, from variables to kinds
        # the first map contains all variables used in a method
        # the second map contain all variables as returns
        self.env = dict()
        # temp map for storing all variables used in a method, mapping from variable to kinds.
        self.tenv = dict()
        # temp map for storing all variables in returns, mapping from variable to kinds.
        self.xenv = dict()
        # check if a return variable is assigned
        # we use this list to remove variables
        self.reenv = []
        self.errors = []

        # List of builtins, we use this array to tell the kind collector that a missing definition for a function name is not an error
        self.builtins = [ 'choose' ]

    def preRegister(self, ctx: QXMethod):
        """Pass 1: Register method signatures so declaration order doesn't matter."""
        func_name = str(ctx.ID())
        
        # Scrape parameters
        temp_tenv = {}
        for binding in ctx.bindings():
            temp_tenv[str(binding.ID())] = binding.type()
            
        # Scrape returns
        temp_xenv = {}
        for ret in ctx.returns():
            temp_xenv[str(ret.ID())] = ret.type()
            
        # Register the signature into the environment globally!
        self.env[func_name] = (temp_tenv, temp_xenv)

    def visitMethod(self, ctx: QXMethod):
        x = str(ctx.ID())
        self.tenv = dict()
        self.xenv = dict()

        for binding in ctx.bindings():
            y = str(binding.ID())
            tv = binding.type()
            self.tenv.update({y:tv})

        for binding in ctx.bindings():
            tv = binding.type()
            if not tv.accept(self):
                return False

        x_ = True
        for elem in ctx.returns():
            y = str(elem.ID())
            tv = elem.type()
            if not tv.accept(self):
                return False
            self.xenv.update({y: tv})

        self.reenv = self.xenv.copy()

        for condelem in ctx.conds():
            condelem.accept(self)

        tenvv = self.tenv.copy()

        for stmt in ctx.stmts():
            x_ = x_ and stmt.accept(self)
        
        self.env.update({x: (tenvv,self.xenv)})

        return x_

    def visitProgram(self, ctx: QXProgram):
        for elem in ctx.topLevelStmts():
            if isinstance(elem, QXMethod):
                v = elem.accept(self)
                if not v:
                    # self.errors.append(f"CollectKind Error: Error in method {str(elem.ID())}, line_no: {ctx.line_number()}")
                    return False
        return True

    def visitBind(self, ctx: QXBind):
        var_name = str(ctx.ID())
        ty = self.tenv.get(str(ctx.ID()))

        if ctx.type() is not None:
            v = compareType(ty, ctx.type())
            if not v:
                self.errors.append(f'CollectKind Error: Type-check failed for {var_name} in bind, expected type {ty}, found type {ctx.type()}. line_no: {ctx.line_number()}')
            return v
        elif ty is not None:
            return True
        else:
            ty1 = self.xenv.get(str(ctx.ID()))
            if ty1 is None:
                print(self.xenv)
                self.errors.append(f"CollectKind Error: Undefined classical variable '{var_name}' used. line_no: {ctx.line_number()}")
                return False
            # print(f'Attempting to remove {var_name} from {self.reenv}')
            # self.reenv.remove(var_name)
            if var_name in self.reenv:
                del self.reenv[var_name]

            if ctx.type() is not None:
                v = compareType(ty1, ctx.type())
                if not v:
                    self.errors.append(f'CollectKind Error: Type-check failed for {var_name} in bind, expected type {ty1}, found type {ctx.type()}. line_no: {ctx.line_number()}')
                return v
            else:
                return True

    def visitSingleT(self, ctx:TySingle):
        return True

    def visitFun(self, ctx: TyFun):
        return True


    def visitQ(self, ctx: TyQ):
        return ctx.flag().accept(self)


    def visitBin(self, ctx: QXBin):
        return ctx.left().accept(self) and ctx.right().accept(self)


    def visitUni(self, ctx: QXUni):
        return ctx.next().accept(self)

    def visitNum(self, ctx: QXNum):
        return True

    def visitInit(self, ctx: QXInit):
        y = str(ctx.binding().ID())
        tv = ctx.binding().type()
        if tv.accept(self):
            self.tenv.update({y: tv})
            return True

        # failed to derive an acceptable type, add error
        self.errors.append(f"CollectKind Error: Could not derive type from {ctx} line_no: {ctx.line_number()}")
        return False

    def visitCast(self, ctx: QXCast):
        v = ctx.qty().accept(self)
        for elem in ctx.locus():
            v = v and elem.accept(self)
        return v

    def visitQAssign(self, ctx: QXQAssign):
        v = True
        for elem in ctx.locus():
            v = v and elem.accept(self)
        v = v and ctx.exp().accept(self)
        return v
    
    def visitOracle(self, ctx: QXOracle):
        v = True
        for binding in ctx.bindings(): # Note: do not visitBind here
            if str(binding.ID()) not in self.tenv:
                type = binding.type()
                if type is None:
                    type = QXQTy()
                self.tenv.update({str(binding.ID()):type})
            else:
                # the binding is already in our type environment, do we need to reconcile the types?
                pass
        
        for i in ctx.kets(): # was vectors()?
            v = v and i.accept(self)
        return v
    
    def visitSKet(self, ctx: QXSKet):
        return ctx.vector().accept(self)

    def visitQRange(self, ctx: QXQRange):
        return ctx.crange().accept(self)
    
    def visitCRange(self, ctx: QXCRange):
        return ctx.left().accept(self) and ctx.right().accept(self)

    def isBitType(self, t: QXType):
        if isinstance(t, TySingle):
            return t.type() == "nat" or t.type() == "real" or t.type() == "bool"

    def visitMeasure(self, ctx: QXMeasure):
        v = True
        for elem in ctx.locus():
            v = v and elem.accept(self)
        for id in ctx.ids():
            ty = self.tenv.get(str(id.ID()))
            if ty is not None:
                v = v and self.isBitType(ty)
            else:
                ty1 = self.xenv.get(str(id.ID()))
                if ty1 is None:
                    self.errors.append(f'CollectKind Error: When visiting measure(...) {id} has no type in the return bindings. line_no: {ctx.line_number()}')
                    return False
                if str(id.ID()) in self.reenv:
                    del self.reenv[id]
                v = v and self.isBitType(ty1)
        return v


    def visitCAssign(self, ctx: QXCAssign):
        v = ctx.aexp().accept(self)
        v = v and str(ctx.ID())
        return v

    def visitIf(self, ctx: QXIf):
        v = ctx.bexp().accept(self)
        for elem in ctx.stmts():
            v = v and elem.accept(self)
        return v

    def visitFor(self, ctx: QXFor):
        v = ctx.crange().accept(self)

        old_tenv = self.tenv.copy()
        self.tenv.update({str(ctx.ID()): TySingle("nat")})

        for ielem in ctx.inv():
            v = v and ielem.accept(self)

        for elem in ctx.stmts():
            v = v and elem.accept(self)
        
        self.tenv = old_tenv

        return v

    def visitSum(self, ctx: QXSum):
        # create a copy of the previous type environment to maintain the sum's scope
        old_tenv = self.tenv.copy()

        v = True
        for elem in ctx.sums():
            # extract the id from the sum and add it to the type environment
            self.tenv.update({str(elem.ID()):TySingle("nat")})
            v = v and elem.accept(self)

        v = v and ctx.amp().accept(self)
        v = v and ctx.kets().accept(self)

        self.tenv = old_tenv
        return v

    def visitCall(self, ctx: QXCall):
        func_name = str(ctx.ID())
        if func_name in self.env.keys() or func_name in self.builtins: # A good question is where to we get a list of builtins from? Right now, we store them in the class, but we really need a more accurate method of tracking them
            v = True
            for elem in ctx.exps():
                v = v and elem.accept(self)
            return v

        self.errors.append(f"CollectKind Error: Attempted to call undefined method '{func_name}'. line_no: {ctx.line_number()}")
        return False
    
    def visitAssert(self, ctx: QXAssert):
        if isinstance(ctx.spec(), QXQSpec):
            return True
        return ctx.spec().accept(self)

    def get_kenv(self):
        """Returns the kenv used by TypeCollector and TypeChecker"""
        return self.env