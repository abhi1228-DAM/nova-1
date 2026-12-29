"""Translate a single supported command to a simulation-only request."""
import argparse
from pathlib import Path
import re
import subprocess
import unicodedata

NAMES = {
    "cube": 0, "amber cube": 0, "orange cube": 0, "block": 0,
    "bottle": 1, "red bottle": 1,
    "sphere": 2, "white sphere": 2, "ball": 2, "white ball": 2,
}
TELUGU = {"క్యూబ్": 0, "బాటిల్": 1, "ఎర్ర బాటిల్": 1, "బంతి": 2, "తెల్ల బంతి": 2}


def parse(text):
    text = " ".join(unicodedata.normalize("NFC", text).casefold().split()).rstrip(".!?")
    match = re.fullmatch(r"(?:please )?(?:bring|fetch|get|retrieve|pick up) (?:me )?(?:the |a |an )?(.+?)(?: please)?", text)
    if match and match[1] in NAMES:
        return NAMES[match[1]]
    match = re.fullmatch(r"(?:నాకు )?(.+?) (?:తీసుకురా|తీసుకురండి)", text)
    if match and match[1] in TELUGU:
        return TELUGU[match[1]]
    raise ValueError("Request rejected. Name one object, e.g. Bring me the red bottle.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("request")
    parser.add_argument("--shuffle", action="store_true")
    parser.add_argument("--moving", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    try:
        item = parse(args.request)
    except ValueError as exc:
        parser.error(str(exc))
    command = ["bash", "Preview.command", f"-NovaFetch={item}"]
    if args.shuffle:
        command.append("-Shuffle")
    if args.moving:
        command.append("-MovingGate")
    print(" ".join(command), flush=True)
    if not args.dry_run:
        subprocess.run(command, check=True, cwd=Path(__file__).resolve().parents[1])
