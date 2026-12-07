from asts.qafny.helpers import compareType
from asts.qafny.program import QafnyProgramVisitor
from asts.qafny.nodes import *


"""
When collecting 'kinds' (i.e. base types), the scope matters.
Things that "push" scope:
 * functions
 * loops
 * sums (QXSum)
 * lambdas/oracle functions
A more advanced kind collector should track the variables for each scope in a nested manner (i,e func_a@loop0@sum_xyz), but we are only tracking the variables for the top-level function
"""



class QafnyKindChecker(QafnyProgramVisitor):
    """Implements a kind collector through the visitor pattern.
    The kenv is stored in env and can be retrieved through `get_kenv()`
    The visitor method returns a boolean indicating 
    """

    def __init__(self):
        
        
        
        
        self.env = dict()
        
        self.tenv = dict()
        
        self.xenv = dict()
        
        
        self.reenv = []
        self.errors = []

        
        self.builtins = [ 'choose' ]

    def preRegister(self, ctx: QXMethod):
        """Pass 1: Register method signatures so declaration order doesn't matter."""
        func_name = str(ctx.ID())
        
        
        temp_tenv = {}
        for binding in ctx.bindings():
            temp_tenv[str(binding.ID())] = binding.type()
            
        
        temp_xenv = {}
        for ret in ctx.returns():
            temp_xenv[str(ret.ID())] = ret.type()
            
        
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
        for binding in ctx.bindings(): 
            if str(binding.ID()) not in self.tenv:
                type = binding.type()
                if type is None:
                    type = QXQTy()
                self.tenv.update({str(binding.ID()):type})
            else:
                
                pass
        
        for i in ctx.kets(): 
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
        
        old_tenv = self.tenv.copy()

        v = True
        for elem in ctx.sums():
            
            self.tenv.update({str(elem.ID()):TySingle("nat")})
            v = v and elem.accept(self)

        v = v and ctx.amp().accept(self)
        v = v and ctx.kets().accept(self)

        self.tenv = old_tenv
        return v

    def visitCall(self, ctx: QXCall):
        func_name = str(ctx.ID())
        if func_name in self.env.keys() or func_name in self.builtins: 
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