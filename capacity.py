def effective_capacity(value):
    return 4 if value is None else value


def describe_capacity(value):
    return f"Capacity: {effective_capacity(value)}"
