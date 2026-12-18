import ast

# first_line(node) → 1 for a function with an @ line on line 1 and its def on line 2
def first_line(node):
    if len(node.decorator_list) > 0:
        return node.decorator_list[0].lineno
    return node.lineno


def functions_in(file_text):
    tree=ast.parse(file_text)
    results=[]
    for node in tree.body:
        if isinstance(node,ast.ClassDef):
            for subnode in node.body:
                if isinstance(subnode, ast.FunctionDef) or isinstance(subnode, ast.AsyncFunctionDef):
                    results.append((node.name+"."+subnode.name, first_line(subnode), subnode.end_lineno))
        if isinstance(node, ast.FunctionDef) or isinstance(node, ast.AsyncFunctionDef):
             results.append((node.name, first_line(node), node.end_lineno))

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

def names_used(file_text,ranges):
    tree=ast.parse(file_text)
    names=set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        if isinstance(node.func, ast.Name):
            name=node.func.id
        elif isinstance(node.func, ast.Attribute):
            name=node.func.attr
        else:  
            continue
        for start, end in ranges:
            for line_number in range(start, end + 1):
                if node.lineno == line_number:
                    names.add(name)
    return names