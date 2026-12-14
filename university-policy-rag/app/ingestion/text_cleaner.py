import re


def clean(text):
    # Remove running furniture and misleading module banners above the divider.
    body = re.split(r"(?m)^={10,}\s*$", text, maxsplit=1)[-1]
    body = re.sub(r"(?m)^Page \d+ of \d+ \|.*$", "", body)
    out = []
    for line in body.splitlines():
        line = " ".join(line.split())
        if not line:
            if out and out[-1]:
                out.append("")
            continue
        boundary = re.match(
            r"^(?:SECTION |\d+\. |Operational Compliance Note|[A-Z &-]{5,}:)", line
        )
        if (
            not out
            or boundary
            or not out[-1]
            or line.startswith("- ")
            or out[-1].startswith("- ")
            or out[-1].endswith((")", ":"))
            or out[-1].startswith("SECTION ")
        ):
            out.append(line)
        else:
            out[-1] += " " + line
    return "\n".join(out).strip()
