import json
from pathlib import Path


DATA_DIR = Path("data/synthetic")


def read_rows(filename):
    path = DATA_DIR / filename
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as file:
        return json.load(file)


def write_rows(filename, rows):
    path = DATA_DIR / filename
    text = json.dumps(rows, ensure_ascii=False, indent=2) + "\n"
    if not path.exists() or path.read_text(encoding="utf-8") != text:
        temporary_path = path.with_suffix(".json.tmp")
        temporary_path.write_text(text, encoding="utf-8")
        temporary_path.replace(path)


def make_orders(existing):
    orders = list(existing)
    known_ids = {row["order_number"] for row in orders}
    sample_ids = ["123456", "234567", "001234"]
    sample_ids.extend(f"{450000 + index:06d}" for index in range(1, 18))
    statuses = ["in_transit", "delayed", "processing", "delivered"]

    for index, order_number in enumerate(sample_ids, start=1):
        if order_number in known_ids:
            continue
        orders.append(
            {
                "order_number": order_number,
                "customer_id": f"C{index:03d}",
                "status": statuses[(index - 1) % len(statuses)],
                "expected_delivery_date": f"2026-12-{index + 7:02d}",
            }
        )
    return orders


def make_samples(orders, is_holdout):
    lookup = {row["order_number"]: row["customer_id"] for row in orders}
    order_numbers = list(lookup)
    count = 10 if is_holdout else 30
    samples = []

    dev_questions = [
        "When will order {order} for customer {customer} arrive?",
        "Has order #{order} shipped? Our customer ID is {customer}.",
        "Could you confirm the current delivery status for order {order}? Customer ID: {customer}.",
        "Order {order} is still outstanding. Do you have a delivery update for {customer}?",
        "Please check order {order} for customer {customer}. Do you have an ETA?",
        "We need an update on shipment for order {order}. Customer ID: {customer}.",
    ]
    holdout_questions = [
        "Our receiving team is planning ahead. Where is order {order} for account {customer}?",
        "Could you tell us whether order {order} is due this week? The customer ID is {customer}.",
        "We have not seen the parcel yet. Can you trace order #{order} for {customer}?",
    ]
    other_questions = [
        "Can you send me your latest product catalog?",
        "Can someone help me update my billing address?",
        "Where can I download the warranty form?",
        "Do you offer volume discounts for workshops?",
        "How do I open a trade account?",
        "Can I get the installation guide for this product?",
    ]

    for index in range(1, count * 2 + 1):
        # Different order references and phrasing keep the holdout messages distinct.
        offset = 11 if is_holdout else 0
        order_number = order_numbers[(index - 1 + offset) % len(order_numbers)]
        customer_id = lookup[order_number]
        intent = "delivery_status_inquiry"
        subject = "Delivery status"
        questions = holdout_questions if is_holdout else dev_questions
        body = questions[(index - 1) % len(questions)].format(
            order=order_number, customer=customer_id
        )

        if index % 5 == 0:
            intent = "other"
            subject = "Product or account question"
            body = (
                ["Who handles returns for defective parts?", "Can I get a copy of our invoice?"][
                    (index // 5 - 1) % 2
                ]
                if is_holdout
                else other_questions[(index // 5 - 1) % len(other_questions)]
            )
            order_number = None
            customer_id = None
        elif index % 5 == 3:
            subject = "Order number unavailable"
            if is_holdout:
                body = f"Has the parcel left your warehouse? Account {customer_id} does not have the order reference."
            else:
                body = f"My customer ID is {customer_id}. Can you tell me when my shipment will arrive?"
            order_number = None
        elif index % 5 == 4:
            customer_id = f"C{900 + index + offset:03d}"
            subject = "Shipment inquiry"
            body = (
                f"Please trace order {order_number} under our account {customer_id}."
                if is_holdout
                else f"Can you check delivery on order {order_number} for customer {customer_id}?"
            )
        elif index % 10 == 7:
            subject = "Missing customer number"
            body = f"Has order {order_number} shipped? I cannot find my customer ID."
            customer_id = None

        prefix = "HOLDOUT" if is_holdout else "EMAIL"
        if index > count:
            body += f" Our email reference is REF-{prefix}-{index:03d}."
        message_id = f"{prefix}-{index:03d}"
        email = {"message_id": message_id, "subject": subject, "body": body}
        label = {
            "message_id": message_id,
            "intent": intent,
            "customer_id": customer_id,
            "order_number": order_number,
        }
        samples.append((email, label))
    return samples


def merge_samples(email_file, label_file, samples, target):
    emails = read_rows(email_file)
    labels = read_rows(label_file)
    email_ids = {row["message_id"] for row in emails}
    label_ids = {row["message_id"] for row in labels}

    if len(email_ids) != len(emails) or len(label_ids) != len(labels):
        raise SystemExit(f"Duplicate message IDs in {email_file} or {label_file}.")
    if email_ids != label_ids:
        raise SystemExit(
            f"Existing files do not match: {email_file} and {label_file}. "
            f"Missing labels: {sorted(email_ids - label_ids)}. "
            f"Unknown label IDs: {sorted(label_ids - email_ids)}. No files were changed."
        )

    existing_bodies = {row["body"] for row in emails}
    next_id = target + 1
    for email, label in samples:
        if len(emails) >= target:
            break
        if email["body"] in existing_bodies:
            continue
        message_id = email["message_id"]
        prefix = message_id.rsplit("-", 1)[0]
        while message_id in email_ids:
            message_id = f"{prefix}-{next_id:03d}"
            next_id += 1
        emails.append({**email, "message_id": message_id})
        labels.append({**label, "message_id": message_id})
        email_ids.add(message_id)
        existing_bodies.add(email["body"])

    if len(emails) < target:
        raise SystemExit(f"Could not reach {target} unique emails in {email_file}.")
    return emails, labels


def main():
    if not Path("read_email.py").is_file():
        raise SystemExit("Run this script from the repository root next to read_email.py.")

    existing_orders = read_rows("orders.json")
    order_ids = {order["order_number"] for order in existing_orders}
    if len(order_ids) != len(existing_orders):
        raise SystemExit("Duplicate order numbers in orders.json. No files were changed.")
    orders = make_orders(existing_orders)

    emails, labels = merge_samples(
        "emails.json", "email_labels.json", make_samples(orders, is_holdout=False), 30
    )
    holdout, holdout_labels = merge_samples(
        "emails_holdout.json",
        "email_labels_holdout.json",
        make_samples(orders, is_holdout=True),
        10,
    )

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    write_rows("orders.json", orders)
    write_rows("emails.json", emails)
    write_rows("email_labels.json", labels)
    write_rows("emails_holdout.json", holdout)
    write_rows("email_labels_holdout.json", holdout_labels)
    print(f"Ready: {len(emails)} development emails, {len(holdout)} holdout emails, {len(orders)} orders.")


if __name__ == "__main__":
    main()

