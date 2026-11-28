from asts.dafny.nodes import DXType, SeqType, DXAExp, DXIndex


def genType(n: int, t: DXType):
    """Generates a nested Dafny sequence type of depth n."""
    for i in range(n):
        t = SeqType(t)
    return t


def updateInd(lexp:[DXAExp], ind: DXAExp):
    tmp = []
    for elem in lexp:
        tmp += [DXIndex(elem,ind)]
    return tmp
