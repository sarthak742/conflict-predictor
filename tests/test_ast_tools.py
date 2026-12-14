from ast_tools import functions_in
def test_one_function():
    text="""def format_money(amount):
    x = f"₹{amount:.2f}"
    return x"""
    assert functions_in(text) == [("format_money", 1, 3)]  

def test_variable_and_2_functions():
    text="""prices = {"apple":30 , "bread":45}
def get_price(item):
    return prices[item]
def apply_discount(price):
    return price*0.9
"""
    assert functions_in(text) == [("get_price", 2, 3), ("apply_discount", 4, 5)]

def test_class_with_method():
    text="""class Cart:
    def total(self):
        return 0
def helper():
    return 1"""
    assert functions_in(text) == [("Cart.total", 2, 3), ("helper", 4, 5)]

def test_nested_functions():
    text="""def outer():
    x = 1
    def inner():
        return x
    return inner"""
    assert functions_in(text) == [("outer", 1, 5)]