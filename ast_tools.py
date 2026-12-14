import ast


def functions_in(file_text):
    tree=ast.parse(file_text)
    results=[]
    for node in tree.body:
        if isinstance(node,ast.ClassDef):
            for subnode in node.body:
                if isinstance(subnode, ast.FunctionDef):
                    results.append((node.name+"."+subnode.name, subnode.lineno, subnode.end_lineno))
        if isinstance(node, ast.FunctionDef):
            results.append((node.name, node.lineno, node.end_lineno))

    return results

if __name__=="__main__":
    text = """class Cart:
    def total(self):
        return 0
def helper():
    return 1
"""
    print(functions_in(text))