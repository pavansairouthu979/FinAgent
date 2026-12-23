import argparse, codecs, csv, requests
from pathlib import Path
from stream_unzip import stream_unzip
from itertools import islice


def download(limit):
    out = Path("data/complaints.csv")
    out.parent.mkdir(exist_ok=True)
    if out.exists():
        print("Reusing", out)
        return
    with requests.get(
        "https://files.consumerfinance.gov/ccdb/complaints.csv.zip",
        stream=True,
        timeout=180,
    ) as response:
        response.raise_for_status()
        for name, _, chunks in stream_unzip(response.iter_content(65536)):
            if not name.lower().endswith(b".csv"):
                for _ in chunks:
                    pass
                continue

            def lines():
                buf = ""
                for text in codecs.iterdecode(chunks, "utf-8-sig"):
                    parts = (buf + text).split("\n")
                    buf = parts.pop()
                    for line in parts:
                        yield line + "\n"
                if buf:
                    yield buf

            reader = csv.DictReader(lines())
            if not {"Issue", "Product"} <= set(reader.fieldnames):
                raise ValueError("Unexpected CFPB schema")
            columns = ["Product", "Issue", "Sub-issue", "Consumer complaint narrative"]
            with out.with_suffix(".tmp").open("w", newline="", encoding="utf8") as f:
                writer = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
                writer.writeheader()
                writer.writerows(islice(reader, limit or None))
            out.with_suffix(".tmp").replace(out)
            print(out)
            return
    raise ValueError("No complaints CSV found")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--limit", type=int, default=10000)
    download(p.parse_args().limit)
