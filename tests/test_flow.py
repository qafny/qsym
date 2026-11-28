import os
import traceback
import rich
from antlr4 import FileStream, CommonTokenStream
from asts.commons.transformers import QafnyToDafnyTransformer
from asts.qafny.kinds import QafnyKindChecker
from asts.qafny.types import QafnyTypeChecker, QafnyTypeCollector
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

        continue

    # Kind Checker
    try:
        kind_checker = QafnyKindChecker()
        kind_state = kind_checker.visit(qafny_ast)

        if not kind_state:
            print(f"{os.path.basename(filename)}: [Kind Checker] State FAIL")

            continue
        else:
            print(f"{os.path.basename(filename)}: [Kind Checker] PASS")
            kind_env = kind_checker.get_kenv()
            rich.print(f"{os.path.basename(filename)}: [cyan]kind_env[/]: {kind_env}")

    except Exception as e:
        print(f"{os.path.basename(filename)}: [Kind Checker] FAIL")
        print(traceback.format_exc())

        continue

    # Type Collector
    try:
        type_collector = QafnyTypeCollector(kind_checker.get_kenv())
        type_state = type_collector.visit(qafny_ast)

        print(f"{os.path.basename(filename)}: [Type Collector] PASS")

    except Exception as e:
        print(f"{os.path.basename(filename)}: [Type Collector] FAIL")
        print(traceback.format_exc())

        continue

    # Type Checker
    # TODO: Update the renv, counter appropriately.
    try:
        type_checker = QafnyTypeChecker(kind_checker.get_kenv(), type_collector.get_env(), [], 0)
        type_state = type_checker.visit(qafny_ast)

        if not type_state:
            print(f"{os.path.basename(filename)}: [Type Checker] State FAIL")
            continue
        else:
            print(f"{os.path.basename(filename)}: [Type Checker] PASS")
            type_env = type_checker.get_tenv()

            rich.print(f"{os.path.basename(filename)}: [cyan]type_env[/]: {type_env}")

    except Exception as e:
        print(f"{os.path.basename(filename)}: [Type Checker] FAIL")
        print(traceback.format_exc())

        continue

    # Qafny to Dafny AST
    # TODO: There is a huge chance that this breaks as we are supposed to override every method in QafnyProgramGenerator
    # when defining QafnyToDafnyTransformer.
    # TODO: We need to check this in QafnyToDafnyTransformer and update it appropriately.
    try:
        q2d_transformer = QafnyToDafnyTransformer(kind_env, type_env)
        dafny_ast = q2d_transformer.visit(qafny_ast)

        print(f"{os.path.basename(filename)}: [Qafny AST to Dafny AST] PASS")

    except Exception as e:
        print(f"{os.path.basename(filename)}: [Qafny AST to Dafny AST] FAIL")
        print(traceback.format_exc())

        continue