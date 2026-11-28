import antlr4
from asts.dafny.nodes import DXAExp
from asts.qafny.nodes import *
from asts.qafny.nodes import QXQRange, QXQTy


def isAntlrNode(obj):
    return isinstance(obj, antlr4.tree.Tree.TerminalNodeImpl)


def coerceStr(obj):
    return obj.getText() if isAntlrNode(obj) else str(obj)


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


def joinRange(q1:QXQRange, qs:list[QXQRange]):
    tmp = []
    for i in range(len(qs)):
        elem = qs[i]
        if q1.ID() == elem.ID() and compareAExp(elem.crange().right(), q1.crange().left()): #q1=q[i, i+1), qs=q[0, i)...
                tmp += [QXQRange(q1.ID(), QXCRange(elem.crange().right(), q1.crange().left()))] + qs[i+1:len(qs)]
                return tmp
        else:
            tmp += [elem]
    tmp += [q1]
    return tmp


def joinLocus(q1:list[QXQRange], qs:list[QXQRange]):
    for elem in q1:
        qs=joinRange(elem,qs)
    return qs


def getVars(q: list[QXQRange]):
    tmp = []
    for elem in q:
        tmp += [elem.ID()]
    return tmp


def findLocus(q: list[str], qs:list[list[QXQRange]]):
    tmp = []
    for i in range(len(qs)):
        elem = qs[i]
        if set(q) <= set(getVars(elem)):
            return elem,(tmp + qs[i+1:len(qs)])
    return None


def compareQRange(q1: QXQRange, q2: QXQRange):
    return (str(q1.ID()) == str(q2.ID())
            and compareAExp(q1.crange().left(),q2.crange().left())
            and compareAExp(q1.crange().right(),q2.crange().right()))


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


def compareSubLocus(q1: [QXQRange], q2: [([QXQRange], QXQTy, int)]):
    vs = []
    for i in q1:
        for loc, qty, num in q2:
            tmpres = compareLocus(q1[i], loc)
            if tmpres == [] or tmpres:
                vs.append((loc, qty, num))
                break
    return vs


def equalLocusEnv(q1: [QXQRange], qs: [([QXQRange], QXQTy, int)]):
    vs = None
    for elem, ty, num in qs:
        vs = compareLocus(q1, elem)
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

    if isinstance(ty, TyEn) and isinstance(ty1, TyNor):
        return ty

    if isinstance(ty, TyNor) and isinstance(ty1, TyEn):
        return ty1

    if isinstance(ty, TyHad) and isinstance(ty1, TyEn):
        return ty1

    if isinstance(ty, TyEn) and isinstance(ty1, TyHad):
        return ty

    if isinstance(ty, TyNor) and isinstance(ty1, TyHad):
        return TyEn(QXNum(1))

    if isinstance(ty, TyHad) and isinstance(ty1, TyNor):
        return TyEn(QXNum(1))

    if isinstance(ty, TyHad) and isinstance(ty1, TyHad):
        return TyEn(QXNum(1))

    if isinstance(ty, TyNor) and isinstance(ty1, TyNor):
        return ty


def compareSingle(qs: [QXQRange], qv: [QXQRange]):
    if len(qv) != 1:
        return None

    elem = qv[0]
    vs = []
    for i in range(len(qs)):
        v = qs[i]
        if elem.location() == v.location():
            if compareAExp(elem.crange().left(), v.crange().left()):
                if compareAExp(elem.crange().right(), v.crange().right()): #(exactmatch, vs, [])
                    qv = []
                    vs += (qs[i+1:len(qs)])
                    return QXQRange(location=elem.location(), crange=v.crange()), vs, qv
                else: #(matched_qxrange, vs, [remaining_qxrange])
                    qv = [QXQRange(location=elem.location(), crange=QXCRange(v.crange().right(), elem.crange().right()))]
                    vs += (qs[i+1:len(qs)])
                    return QXQRange(location=elem.location(), crange=v.crange()), vs, qv
        vs += [v]

    return None


def subLocusGen(q: [QXQRange], qs: [([QXQRange], QXQTy, int)]):
    rev = []
    floc = []
    type = None
    for i in range(len(qs)):
        elem, qty, num = qs[i]
        if isinstance(qty, TyEn):
            vs = compareLocus(elem, q)
            if vs is None:
                rev += [(elem, qty, num)]
            elif vs == []:
                floc += elem
                type = compareType(qty, type)
                rev += (qs[i + 1:len(qs)])
                return (floc, type, rev, num)
            else:
                q = vs
                floc += elem
                type = compareType(qty, type)

        if isinstance(qty, TyNor) or isinstance(qty, TyHad):
            re = compareSingle(q, elem)
            if re is not None:
                qxv, vs, qv = re
                if vs == []:
                    floc += [qxv]
                    type = compareType(qty, type)
                    rev += qv + (qs[i + 1:len(qs)])
                    return (floc, type, rev, num)
                else:
                    floc += [qxv]
                    type = compareType(qty, type)
                    rev += qv
            else:
                rev += [qs[i]]

    sl = compareSubLocus(q, qs)

    if len(sl) > 0:
        floc = []
        for loc, ty, num in sl:
            type = compareType(ty, type)
            floc.extend(loc)

        slrev = []
        for loc, qty, num in qs:
            if loc not in floc:
                slrev.append((loc, qty, num))

        return (floc, type, slrev, -1)

    if floc is not None:
        return floc, type, rev, -1

    return None


def sameLocus(q: [QXQRange], qs : [([QXQRange], QXQTy, int)]):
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


def subRangeLocus(elem: QXQRange, qs: [QXQRange]):
    vs = []
    for i in range(len(qs)):
        v = qs[i]
        if elem.location() == v.location():
            if compareAExp(elem.crange().left(), v.crange().left()):
                if compareAExp(elem.crange().right(), v.crange().right()):
                    vs += (qs[i + 1:len(qs)])
                    return vs
                else:
                    vs += [QXQRange(location=elem.location(), crange=[QXCRange(v.crange().right(), elem.crange().right())])] + (qs[i + 1:len(qs)])
                    return vs
        vs = vs + [qs[i]]
    return None


def subRangeLoci(q: [QXQRange], qs: [QXQRange]):
    for elem in q:
        qs = subRangeLocus(elem, qs)
        if qs is None:
            return None
    return qs



def equalEnv(qs1: [([QXQRange], QXQTy,int)], qs2: [([QXQRange], QXQTy, int)]):
    vs = None
    for elem, ty, num in qs1:
        vs = equalLocusEnv(elem, qs2)
        if vs is not None:
            return vs
    return vs


def subLocus(q: [QXQRange] , qs: [([QXQRange], QXQTy, int)]):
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


def replaceLocus(t: [QXQRange], r1: QXQRange, r2: QXQRange):
    tmp = []
    for elem in t:
        if compareQRange(elem, r1):
            tmp += [r2]
        else:
            tmp += [elem]
    return tmp


def replaceLoci(t: [QXQRange], r1: [QXQRange], r2: [QXQRange]):
    vs = zip(r1, r2)
    for v1,v2 in vs:
        t = replaceLocus(t, v1, v2)
    return t


def replaceEnvLoci(tenv: [([QXQRange],QXQTy, int)], l1: [QXQRange], l2: [QXQRange]):
    tmp = []
    for elem,ty,num in tenv:
        vs = compareLocus(elem, l1)
        if vs is None:
            tmp += [(elem,ty, num)]
        else:
            tmp += [replaceLoci(elem, l1, l2)]
    return tmp


def substQVar(l:[(str,QXAExp)], v:str):
    for name, elem in l:
        if name == v and isinstance(elem, QXBind):
            return elem.ID()
    return v


def makeMap(ids: list[str], locus: list[QXQRange]):
    tmp = dict()
    for i in range(len(ids)):
        tmp.update({str(ids[i]):locus[i]})
    return tmp


def locateAExp(locus: [QXQRange], r:QXQRange, lexp:[DXAExp]):
    for i in range(len(locus)):
        if compareQRange(locus[i], r):
            return lexp[i]
    return None


def compareComp(t1: QXComp, t2: QXComp):
    return t1.op() == t2.op() and compareAExp(t1.left(),t2.left()) and compareAExp(t1.right(),t2.right())


def addElem(a: QXComp, l: list[QXComp]):
    for elem in l:
        if compareComp(a, elem):
            return l  # already present
    l.append(a)
    return l


def isARange(env: list[(list[QXQRange], QXQTy)], se:list[str]):
    tmp = []
    for elem,ty in env:
        for v in elem:
            if not v.ID() in se:
                tmp += [v.ID()]
    return tmp


def findQAVars(v: QXAExp, vars: list[str]):
    if isinstance(v, QXUni):
        return findQAVars(v.next(), vars)
    if isinstance(v, QXBin):
        return findQAVars(v.left(), vars) + findQAVars(v.right(), vars)
    if isinstance(v, QXNum):
        return []
    if isinstance(v, QXBind):
        return [v.ID()] if v.ID() in vars else []
    return []


def findQVars(v: QXBool, vars: list[str]):
    if isinstance(v, QXLogic):
        return (findQVars(v.left(), vars) + findQVars(v.right(), vars))

    if isinstance(v, QXCNot):
        return findQVars(v.next(), vars)

    if isinstance(v, QXComp):
        return (findQAVars(v.left(), vars) + findQAVars(v.right(), vars))

    return []


def subStrs(a: list[str], b: list[str]):
    for elem in a:
        if not elem in b:
            return False
    return True


def merge_two_dicts(x, y):
    z = x.copy()   # start with keys and values of x
    z.update(y)    # modifies z with keys and values of y
    return z
