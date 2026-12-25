"""Registry of the checks. Each check covers one or more guidelines."""

TU_CHECKS = []          # run once per translation unit
FN_CHECKS = []          # run once per function definition


def check(*ids):
    def deco(f):
        TU_CHECKS.append((frozenset(ids), f))
        return f
    return deco


def function_check(*ids):
    def deco(f):
        FN_CHECKS.append((frozenset(ids), f))
        return f
    return deco


def load():
    from . import lexical, macros, declarations, expressions, pointers    # noqa: F401
    from . import statements, functions, dataflow, library, resources     # noqa: F401
