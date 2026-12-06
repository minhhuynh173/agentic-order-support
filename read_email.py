import json
from pathlib import Path


def load_emails(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8") as file:
        return json.load(file)


def main() -> None:
    path = Path(__file__).resolve().parent / "data" / "synthetic" / "emails.json"

    try:
        emails = load_emails(path)
    except FileNotFoundError:
        print(f"File not found: {path}")
        return
    except json.JSONDecodeError as error:
        print(f"Invalid JSON at line {error.lineno}.")
        return

    print(f"Read {len(emails)} emails.")
    for email in emails:
        print(f"{email['message_id']} | {email['subject']}")


if __name__ == "__main__":
    main()