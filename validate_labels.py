import json
from pathlib import Path

from read_email import load_emails


def main() -> None:
    data_dir = Path("data/synthetic")
    emails = load_emails(data_dir / "emails.json")

    with (data_dir / "email_labels.json").open(encoding="utf-8") as file:
        labels = json.load(file)

    email_ids = [email["message_id"] for email in emails]
    label_ids = [label["message_id"] for label in labels]

    if len(label_ids) != len(set(label_ids)):
        raise SystemExit("Duplicate message ID in email_labels.json.")

    missing_ids = set(email_ids) - set(label_ids)
    unknown_ids = set(label_ids) - set(email_ids)

    if missing_ids or unknown_ids:
        raise SystemExit(
            f"Missing labels: {sorted(missing_ids)}. "
            f"Unknown message IDs: {sorted(unknown_ids)}."
        )

    print(f"Validated labels for {len(emails)} emails.")


if __name__ == "__main__":
    main()
