def ranges_overlap(a, b):
    start_a = a[0]
    end_a = a[1]
    start_b = b[0]
    end_b = b[1]

    if start_a <= end_b and start_b <= end_a:
        return True
    return False