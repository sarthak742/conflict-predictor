import ast
from cProfile import label

from packaging import ranges


def functions_in(file_text):
    tree=ast.parse(file_text)
    results=[]
    for node in tree.body:
        if isinstance(node,ast.ClassDef):
            for subnode in node.body:
                if isinstance(subnode, ast.FunctionDef) or isinstance(subnode, ast.AsyncFunctionDef):
                    results.append((node.name+"."+subnode.name, subnode.lineno, subnode.end_lineno))
        if isinstance(node, ast.FunctionDef) or isinstance(node, ast.AsyncFunctionDef):
            results.append((node.name, node.lineno, node.end_lineno))

    return results

def changed_functions(file_text, ranges):
    functions = functions_in(file_text)
    results = []
    for start, end in ranges:
        for line_number in range(start, end + 1):
            label = "<module>"
            for name, first_line, last_line in functions:
                if first_line <= line_number <= last_line:
                    label = name
                    break
            if label not in results:
                results.append(label)
    return results

