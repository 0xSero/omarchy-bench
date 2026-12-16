import ast
from pathlib import PurePosixPath


def text(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        left = text(node.left)
        right = text(node.right)
        if left is not None and right is not None:
            return None
    return None


def name(node):
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        return node.func.id
    return None


def executable(node):
    if name(node) == "command" and node.args:
        target = text(node.args[0])
        if target:
            return PurePosixPath(target).name
    return None
