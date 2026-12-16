from email.parser import BytesParser
from email import policy
from email.utils import parsedate_to_datetime
from datetime import timezone


def load(path):
    with path.open("rb") as stream:
        return BytesParser(policy=policy.default).parse(stream)


def document(path):
    msg = load(path)
    try:
        dt = parsedate_to_datetime(str(msg["date"]))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        date = dt.astimezone(timezone.utc).date().isoformat()
    except (ValueError, TypeError):
        date = ""
    body = []
    attached = False
    for part in msg.walk():
        if part.get_filename() is not None:
            attached = True
        elif part.get_content_type() == "text/plain":
            body.append(str(part.get_content()))
    return dict(
        sender=next((v for k, v in msg.raw_items() if k.lower() == "from"), ""),
        subject=str(msg.get("subject", "")),
        date=date,
        body="\n".join(body),
        attachment=attached,
    )
