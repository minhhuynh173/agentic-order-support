import re


def normalize_order_number(value: str) -> str:
    return value.strip()

def find_order_numbers(body: str) -> list[str]:
    pattern = r"\border\s+#?([0-9]{6})\b"
    matches = re.findall(pattern, body, flags=re.IGNORECASE)

    unique_orders = []
    for match in matches:
        order_number = normalize_order_number(match)
        if order_number not in unique_orders:
            unique_orders.append(order_number)

    return unique_orders

def classify_lookup(body: str) -> str:
    order_numbers = find_order_numbers(body)

    if not order_numbers:
        return "Missing order number"

    if len(order_numbers) > 1:
        return "Multiple order numbers: needs review"

    return f"Ready to look up order {order_numbers[0]}"


if __name__ == "__main__":
    examples = [
        "Please check order #001234.",
        "When will my shipment arrive? My customer ID is C001.",
        "Please check order 123456 and order 234567.",
        "Order 123456 is late. Could you check order 123456?",
    ]

    for body in examples:
        print(classify_lookup(body))