from asts.dafny.helpers import genType
from asts.dafny.nodes import DXType, SeqType, DXBind, SType, DXAExp, DXIndex
from asts.dafny.substitutions import VariableIDSubstitutionDafnyProgramGenerator
from asts.qafny.helpers import compareQRange
from asts.qafny.nodes import QXQRange, QXQTy, TyNor, TyEn, TyHad, QXCon, QXAExp


def makeVars(locus:[QXQRange], t:QXQTy, n:int):
    """
    Creates the Dafny variable bindings (DXBind) for a given Qafny locus and type.
    This is a core function for mapping Qafny's type system to Dafny's type system.
    """
    tmp = dict()
    if isinstance(t, TyNor):
        for elem in locus:
            tmp.update({elem.location(): DXBind(elem.location(), SeqType(SType("bv1")), n)})

    elif isinstance(t, TyEn):
        num = t.flag().num()
        for elem in locus:
            tmp.update({elem.location(): DXBind(elem.location(), genType(num, SeqType(SType("bv1"))), n)})
        # amplitude comes after the value in hadEn, that should be the precedent
        tmp['amp'] = DXBind("amp", genType(num, SType("real")), n)
    #    tmp += DXBind("amp", genType(num, SType("real")), n)

    elif isinstance(t, TyHad):
        for elem in locus:
            tmp.update({elem.location(): DXBind(elem.location(), SeqType(SType("real")), n)})

    return tmp


def replaceAExp(locus: [QXQRange], r:QXQRange, lexp:[DXAExp], rep: DXAExp):
    re = []
    for i in range(len(locus)):
        if compareQRange(locus[i], r):
            re += [rep] + lexp[i+1:]
            return re
        else:
            re += [lexp[i]]
    return lexp


def makeIndex(id : DXBind, sums: [QXCon]):
    tmp = id
    for elem in sums:
        tmp = DXIndex(tmp, DXBind(elem.ID(),SType("nat")))
    return tmp


def substAllVars(l:[VariableIDSubstitutionDafnyProgramGenerator], v: QXAExp):
    for st in l:
        v = st.visit(v)

    return v
