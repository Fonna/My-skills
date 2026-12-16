#!/usr/bin/env python3
"""Run the sibling agnes-image skill for static sheets or key-pose images."""
from __future__ import annotations

import argparse
import base64
import json
import mimetypes
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

KEY_NAMES = ("AGNES_API_KEY", "agne_api_key")


def user_credentials() -> dict[str, str]:
    values = {}
    if sys.platform == "win32":
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as registry:
                for name in KEY_NAMES:
                    try:
                        value, _ = winreg.QueryValueEx(registry, name)
                        if isinstance(value, str) and value.strip():
                            values[name.casefold()] = value.strip()
                    except FileNotFoundError:
                        pass
        except FileNotFoundError:
            pass
    return values


def provider_environment() -> dict[str, str]:
    env = os.environ.copy()
    normalized = {name.casefold(): value for name, value in env.items()}
    # A desktop process can retain the old key after rotation. Prefer persisted user keys.
    persisted = user_credentials()
    key = next((persisted[name.casefold()] for name in KEY_NAMES if persisted.get(name.casefold())), "")
    if not key:
        key = next((normalized[name.casefold()].strip() for name in KEY_NAMES
                    if normalized.get(name.casefold(), "").strip()), "")
    if key:
        env["AGNES_API_KEY"] = key
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    return env


def make_params(prompt: str, references: list[Path], size: str) -> dict:
    if not prompt.strip():
        raise ValueError("prompt must not be empty")
    images = []
    for reference in references:
        path = reference.expanduser().resolve(strict=True)
        mime = mimetypes.guess_type(path.name)[0]
        if mime not in {"image/png", "image/jpeg", "image/webp"}:
            raise ValueError("reference must be PNG, JPEG, or WebP")
        images.append(f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode("ascii"))
    return {"model": "agnes-image-2.5-flash", "prompt": prompt, "size": size,
            "ratio": "1:1", "image": images, "return_base64": True}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--request", type=Path, help="prepared static-generation.json")
    source.add_argument("--prompt-file", type=Path, help="UTF-8 keypose prompt")
    parser.add_argument("--reference", type=Path, action="append", default=[])
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--size", choices=("1K", "2K", "3K", "4K"), default="2K")
    parser.add_argument("--fallback", action="store_true", help="use only after recorded QC rejection")
    parser.add_argument("--dry-run", action="store_true", help="validate without network or generation")
    args = parser.parse_args()
    references = list(args.reference)
    if args.request:
        if references:
            raise ValueError("static requests must use only the hash-bound reference in static-prompt.json")
        from prepare_image_gen_call import prepare_call
        request = json.loads(args.request.read_text(encoding="utf-8-sig"))
        # Rebuild from the original contract to recheck reference hashes at call time.
        contract_path = args.request.parent / "static-prompt.json"
        contract = json.loads(contract_path.read_text(encoding="utf-8-sig"))
        verified = prepare_call(contract, {"prompt", "referenced_image_paths"})
        if request["call_arguments"] != verified["call_arguments"]:
            raise ValueError("prepared request differs from its verified static-prompt.json")
        call = verified["opaque_fallback_call"] if args.fallback else verified
        arguments = call["call_arguments"]
        prompt = arguments["prompt"]
        references.extend(Path(item) for item in arguments.get("referenced_image_paths", []))
    else:
        if args.fallback:
            raise ValueError("--fallback requires --request")
        prompt = args.prompt_file.read_text(encoding="utf-8-sig")
    params = make_params(prompt, references, args.size)
    output = args.output.expanduser().resolve()
    if output.exists():
        raise ValueError("output already exists; preserve it and select a new attempt path")
    generator = Path(__file__).resolve().parents[2] / "agnes-image" / "scripts" / "generate_image.py"
    if not generator.is_file():
        raise ValueError("sibling agnes-image skill is missing")
    env = provider_environment()
    configured = bool(env.get("AGNES_API_KEY"))
    if args.dry_run:
        print(json.dumps({"dry_run": True, "key_configured": configured,
                          "model": params["model"], "reference_count": len(references),
                          "output": str(output)}, ensure_ascii=False))
        return 0
    if not configured:
        raise ValueError("configure AGNES_API_KEY or agne_api_key in your local environment")
    output.parent.mkdir(parents=True, exist_ok=True)
    # Temporary parameter files contain images/prompts, never credentials. No automatic retry.
    with tempfile.TemporaryDirectory(prefix="agnes-attempt-", dir=output.parent) as temporary:
        staging = Path(temporary)
        params["out_dir"] = str(staging / "images")
        config = staging / "params.json"
        config.write_text(json.dumps(params, ensure_ascii=False), encoding="utf-8")
        result = subprocess.run([sys.executable, str(generator), str(config)], env=env,
                                capture_output=True, text=True, encoding="utf-8", errors="replace")
        for line in result.stdout.splitlines():
            if line.startswith(("PRICE_CHECK=", "PRICE_ALERT:")):
                print(line)
        if result.returncode:
            # Do not echo arbitrary provider responses that might contain private inputs.
            print(f"AGNES_FAILED: generator exit {result.returncode}; no automatic retry", file=sys.stderr)
            return result.returncode
        files = list((staging / "images").glob("*.png"))
        if len(files) != 1:
            raise ValueError("expected exactly one generated image")
        from PIL import Image
        with Image.open(files[0]) as image:
            image.verify()
        # Exclusive create prevents overwriting a prior/concurrent result.
        with files[0].open("rb") as incoming, output.open("xb") as outgoing:
            shutil.copyfileobj(incoming, outgoing)
    print("SAVED=" + str(output))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, OSError, KeyError) as exc:
        print(f"AGNES_BRIDGE_ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
