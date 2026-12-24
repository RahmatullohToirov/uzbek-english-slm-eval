"""Download only explicitly requested GGUF files from pinned upstream revisions."""

import argparse
import hashlib
import shutil
import tempfile
import urllib.request
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / ".models"


@dataclass(frozen=True)
class Model:
    repo: str
    revision: str
    filename: str
    sha256: str

    @property
    def url(self):
        return f"https://huggingface.co/{self.repo}/resolve/{self.revision}/{self.filename}"


QWEN = "Qwen/Qwen2.5-0.5B-Instruct-GGUF"
QWEN_REV = "9217f5db79a29953eb74d5343926648285ec7e67"
MODELS = {
    "qwen-q8": Model(
        QWEN,
        QWEN_REV,
        "qwen2.5-0.5b-instruct-q8_0.gguf",
        "ca59ca7f13d0e15a8cfa77bd17e65d24f6844b554a7b6c12e07a5f89ff76844e",
    ),
    "qwen-q4": Model(
        QWEN,
        QWEN_REV,
        "qwen2.5-0.5b-instruct-q4_k_m.gguf",
        "74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db",
    ),
    "smol-q8": Model(
        "HuggingFaceTB/SmolLM2-360M-Instruct-GGUF",
        "593b5a2e04c8f3e4ee880263f93e0bd2901ad47f",
        "smollm2-360m-instruct-q8_0.gguf",
        "48ab3034d0dd401fbc721eb1df3217902fee7dab9078992d66431f09b7750201",
    ),
}


def verified(path, model):
    if not path.is_file():
        return False
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest() == model.sha256


def weights(name, download=False):
    model = MODELS[name]
    path = CACHE / model.filename
    if verified(path, model):
        return path
    if not download:
        raise ValueError(
            f"Missing or invalid model. Run python -m evaluation.models {name}"
        )
    CACHE.mkdir(exist_ok=True)
    print(f"Fetching {model.filename}", flush=True)
    with tempfile.TemporaryDirectory(dir=CACHE) as folder:
        tmp = Path(folder) / "download"
        with (
            urllib.request.urlopen(model.url, timeout=120) as source,
            tmp.open("wb") as out,
        ):
            shutil.copyfileobj(source, out, length=1024 * 1024)
        if not verified(tmp, model):
            raise ValueError(f"Checksum mismatch for {model.filename}")
        tmp.replace(path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("names", nargs="+", choices=MODELS)
    for name in parser.parse_args().names:
        print("Verified", weights(name, download=True).name, flush=True)
