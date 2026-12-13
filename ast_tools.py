import ast

# functions_in('def format_money(amount):\n    x = ...\n    return x\n')
# → [("format_money", 1, 3)]
def functions_in(source):
    tree = ast.parse(source)
    result = []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            result.append((node.name, node.lineno, node.end_lineno))
    return result
