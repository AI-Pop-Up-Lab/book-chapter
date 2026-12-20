"""Execute the numbered notebooks in isolated kernels, without saving cell output."""
import argparse
import os
from pathlib import Path

import nbformat
from nbclient import NotebookClient
from dotenv import load_dotenv


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start", type=int, choices=range(1, 9), default=1)
    parser.add_argument("--end", type=int, choices=range(1, 9), default=8)
    args = parser.parse_args()
    if args.start > args.end:
        parser.error("--start must not exceed --end")

    micro = Path(__file__).resolve().parent
    os.chdir(micro)
    os.umask(0o077)
    load_dotenv(micro.parent / ".env")
    os.environ.setdefault("MPLBACKEND", "Agg")
    os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")
    # Use 2000-01-01 UTC for repeatable PDF and ZIP metadata. ZIP dates start in 1980.
    os.environ.setdefault("SOURCE_DATE_EPOCH", "946684800")
    if args.start <= 5 and args.end >= 2:
        for key in ("AZURE_OPENAI_BASE_URL", "AZURE_OPENAI_API_KEY"):
            if not os.getenv(key):
                parser.error(f"Set {key} in the environment or repository .env file.")

    for number in range(args.start, args.end + 1):
        path, = (micro / "scripts").glob(f"{number:02d}_*.ipynb")
        print(f"Running {path.name}", flush=True)
        notebook = nbformat.read(path, as_version=4)
        nbformat.validate(notebook)
        NotebookClient(notebook, kernel_name="python3", timeout=None).execute()
        print(f"Finished {path.name}", flush=True)


if __name__ == "__main__":
    main()
