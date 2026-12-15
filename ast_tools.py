import ast
from cProfile import label

from packaging import ranges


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


text = """prices = {"apple":30 , "bread":45}
def get_price(item):
    return prices[item]
def apply_discount(price):
    discount = 10
    discount_amount = (price * discount) / 100
    if discount_amount < 0:
        discount_amount = 0
    final_price = price - discount_amount
    return final_price
"""
print(changed_functions(text, [(5, 6)]))
print(changed_functions(text, [(1, 2)]))