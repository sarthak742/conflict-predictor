from ast_tools import functions_in,changed_functions, names_used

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

def test_inside_one_function():
    ranges=[(5,6)]
    text="""prices = {"apple":30 , "bread":45}
def get_price(item):
    return prices[item]
def apply_discount(price):
    discount = 10
    discount_amount = (price * discount) / 100
    if discount_amount < 0:
        discount_amount = 0
    final_price = price - discount_amount
    return final_price"""
    assert changed_functions(text, ranges) == ["apply_discount"]

def test_module_level_and_a_function():
    ranges=[(1,2)]
    text="""prices = {"apple":30 , "bread":45}
def get_price(item):
    return prices[item]
def apply_discount(price):
    discount = 10
    discount_amount = (price * discount) / 100
    if discount_amount < 0:
        discount_amount = 0
    final_price = price - discount_amount
    return final_price"""
    assert changed_functions(text, ranges) == ["<module>","get_price"]

def test_crossing_functions():
    ranges=[(3,5)]
    text="""prices = {"apple":30 , "bread":45}
def get_price(item):
    return prices[item]
def apply_discount(price):
    discount = 10
    discount_amount = (price * discount) / 100
    if discount_amount < 0:
        discount_amount = 0
    final_price = price - discount_amount
    return final_price"""
    assert changed_functions(text, ranges) == ["get_price","apply_discount"]

def test_two_rages_same_function():
    ranges=[(5,5),(9,9)]
    text="""prices = {"apple":30 , "bread":45}
def get_price(item):
    return prices[item]
def apply_discount(price):
    discount = 10
    discount_amount = (price * discount) / 100
    if discount_amount < 0:
        discount_amount = 0
    final_price = price - discount_amount
    return final_price"""
    assert changed_functions(text, ranges) == ["apply_discount"]

def test_no_ranges():
    ranges=[]
    text="""prices = {"apple":30 , "bread":45}
def get_price(item):
    return prices[item]
def apply_discount(price):
    discount = 10
    discount_amount = (price * discount) / 100
    if discount_amount < 0:
        discount_amount = 0
    final_price = price - discount_amount
    return final_price"""
    assert changed_functions(text, ranges) == []

def test_async_function():
    text="""async def fetch(item):
    return item
class Shop:
    async def load(self):
        return 1"""
    assert functions_in(text) == [("fetch", 1, 2), ("Shop.load", 4, 5)]

def test_decorated_function():
    text="""@login_required
def get_price(item):
    return prices[item]"""
    assert functions_in(text) == [("get_price", 1, 3)]

def test_checkout_names_used_same_line():
    ranges=[(5, 5)]
    text="""from shop.pricing import get_price,apply_discount
def total(cart):
    subtotal=0
    for item in cart:
        subtotal = subtotal + get_price(item)
    final = apply_discount(subtotal)
    return final"""
    assert names_used(text, ranges) == {"get_price"}
def test_checkout_names_used_crossing_lines():
    ranges=[(5, 6)]
    text="""from shop.pricing import get_price,apply_discount
def total(cart):
    subtotal=0
    for item in cart:
        subtotal = subtotal + get_price(item)
    final = apply_discount(subtotal)
    return final"""
    assert names_used(text, ranges) == {"get_price", "apply_discount"}
def test_checkout_no_names_used():
    ranges=[(1, 2)]
    text="""from shop.pricing import get_price,apply_discount
def total(cart):
    subtotal=0
    for item in cart:
        subtotal = subtotal + get_price(item)
    final = apply_discount(subtotal)
    return final"""
    assert names_used(text, ranges) == set()
def test_dotted_names():
    ranges=[(2, 2)]
    text="""def area(r, cart):
    price = cart.get_price("apple")
    return math.floor(r) * helper(price)"""
    assert names_used(text, ranges) == {"get_price"}
def test_name_in_string():
    ranges=[(2, 2)]
    text="""def remind(item):
    print("remember to call get_price(item) later")"""
    assert names_used(text, ranges) == {"print"}

