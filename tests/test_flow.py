import os
import traceback
from antlr4 import FileStream, CommonTokenStream
from parsers.qafny.ExpLexer import ExpLexer
from parsers.qafny.ExpParser import ExpParser
from commons.transformers import QafnyProgramTransformer

test_files = [
    "test1", "test2", "test3", "test4", "test5", "test6", "test7", "test8", "test9",
    "test11", "test12", "test13", "test14", "BellPair", "GHZ", "Teleportation",
    "Superdense", "Shors", "DeutschJozsa", "simon", "DiscreteLog", "Grovers",
    "QPE", "SWAPTest", "AmpAmp", "AmplitudeEstimation", "AppxCounting", "BHSP",
    "FirstAmpEstimate", "FOQA", "LongDistanceEntangle", "NonBoolean", "QFTModQ",
    "SimpleAmpEstimate", "Stabilizer", "StateDistinguishing"
]

DEFAULT_FILENAMES = [f"benchmarks/{f}.qfy" for f in test_files]

for filename in DEFAULT_FILENAMES:
    if not os.path.exists(filename):
        print(f"File not found: {filename}")
        continue
    file_stream = FileStream(filename, encoding="utf-8")
    lexer = ExpLexer(file_stream)
    token_stream = CommonTokenStream(lexer)
    parser = ExpParser(token_stream)
    parse_tree = parser.program()
    errors = parser.getNumberOfSyntaxErrors()
    status = "[PARSE] PASS" if errors == 0 else f"FAIL ({errors} errors)"
    print(f"{os.path.basename(filename)}: {status}")

    try:
        transformer = QafnyProgramTransformer()
        qafny_ast = transformer.visit(parse_tree)

        print(f"{os.path.basename(filename)}: [AST] PASS")

    except Exception as e:
        print(f"{os.path.basename(filename)}: [AST] FAIL")
        print(traceback.format_exc())
