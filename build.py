"""Builds Marks of Excellence Calculator with the settings of a JSONC file."""
import argparse
import ast
import base64
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from xml.etree import ElementTree

HERE = Path(__file__).resolve().parent
COMPILER = HERE.parents[1] / "wotmod-helper" / "wotmod.py"
sys.path.insert(0, str(COMPILER.parent))
from wotmod import (package_client_series, package_name, package_version,
                    render_banner, strip_jsonc_comments, versioned_output)

SRC = HERE / "src"
SOURCES = ("config", "runtime", "calculator", "report", "controller", "entry")
ENTRY = Path("res/scripts/client/gui/mods/mod_marks_of_excellence_calculator.py")
RESOURCES = HERE / "resources"
# Thresholds per region from mastery_fallback.py, embedded as FALLBACK_JSON only with
# <masteryFallback>true</masteryFallback> in meta.xml.
FALLBACK = HERE / "mastery_fallback.json"
ASSETS = tuple("gui/flash/marks-of-excellence-calculator/" + name
               for name in ("card.swf", "Inter-OFL.txt"))


def read_sources():
    """Concatenate the thematic src/*.py files into the single source module
    the wotmod package and the tests both consume. Order matches `SOURCES`:
    config.py first for the DEFAULT_JSON embed step; runtime.py's
    `import BigWorld` is the partition marker for the config-validation exec.
    """
    return b"\n\n".join((SRC / (name + ".py")).read_bytes()
                        for name in SOURCES)


def fallback_enabled(metadata):
    """<masteryFallback> in meta.xml: true packs mastery_fallback.json in, false or no element
    leaves it out. Anything else stops the build, so a typo cannot switch silently."""
    nodes = ElementTree.fromstring(metadata).findall("masteryFallback")
    if not nodes:
        return False
    value = (nodes[0].text or "").strip()
    if len(nodes) > 1 or len(nodes[0]) or value not in ("true", "false"):
        raise ValueError("meta.xml erlaubt höchstens ein <masteryFallback> mit true oder false.")
    return value == "true"


def embed(source, raw, fallback=b""):
    if len(raw) > 65536:
        raise ValueError("Die Konfigurationsdatei darf maximal 64 KiB enthalten.")
    prefix, marker, runtime = source.partition("\nimport BigWorld")
    if not marker:
        raise ValueError("Die Markierung 'import BigWorld' fehlt in der Vorlage.")
    # Load only the check functions: the game code stays inactive.
    names = {"_parse_config", "_plain_id", "_validate_config"}
    functions = [node for node in ast.parse(prefix).body
                 if isinstance(node, ast.FunctionDef) and node.name in names]
    if len(functions) != len(names) or {node.name for node in functions} != names:
        raise ValueError("Die Vorlage enthält keine eindeutige Konfigurationsprüfung.")
    validator = {"base64": base64, "json": json, "re": re}
    exec(compile(ast.Module(body=functions, type_ignores=[]),
                 "src/config.py", "exec"), validator)
    # Strip comments before checking and embedding: the runtime parser accepts them, but they
    # would bloat the bytecode.
    compact = strip_jsonc_comments(raw)
    try:
        cfg = validator["_validate_config"](validator["_parse_config"](compact))
    except (KeyError, TypeError, ValueError, OverflowError, RuntimeError) as exc:
        raise ValueError(f"Ungültige Konfigurationsdatei ({exc}).") from exc
    if cfg["thresholdUrls"] and not cfg["applicationId"]:
        print("Hinweis: applicationId ist leer. Das Paket ruft keine Schadensgrenzen ab.",
              file=sys.stderr)
    prefix, count = re.subn(r"^DEFAULT_JSON = .*$", lambda _: "DEFAULT_JSON = " + repr(compact),
                            prefix, flags=re.MULTILINE)
    if count != 1:
        raise ValueError("Die Vorlage muss genau eine Zeile für DEFAULT_JSON enthalten.")
    try:
        if fallback and not isinstance(json.loads(fallback.decode("ascii")), dict):
            raise ValueError("kein JSON-Objekt")
    except ValueError as exc:
        raise ValueError(f"Ungültige {FALLBACK.name} ({exc}).") from exc
    prefix, count = re.subn(r"^FALLBACK_JSON = .*$", lambda _: "FALLBACK_JSON = " + repr(fallback),
                            prefix, flags=re.MULTILINE)
    if count != 1:
        raise ValueError("Die Vorlage muss genau eine Zeile für FALLBACK_JSON enthalten.")
    return prefix + marker + runtime


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--force", action="store_true",
                        help="Vorhandenes Zielpaket nach erfolgreicher Prüfung ersetzen")
    parser.add_argument("--config", type=Path, default=HERE / "config.jsonc",
                        help="JSONC-Datei mit Build-Vorgaben (Standard: config.jsonc neben build.py)")
    parser.add_argument("--output", type=Path,
                        help="Zielpaket mit Version aus meta.xml (Standard: ../marks-of-excellence-calculator.<Version>.wotmod)")
    args = parser.parse_args()
    metadata = (HERE / "meta.xml").read_bytes()
    version = package_version(metadata)
    dest = versioned_output(version, HERE.parent, "marks-of-excellence-calculator", args.output)
    if dest.suffix.lower() != ".wotmod" or dest.is_symlink() or dest.is_dir():
        raise ValueError("Das Ziel muss eine reguläre .wotmod-Datei sein.")
    if dest.exists() and not args.force:
        raise ValueError(f"Ziel existiert bereits: {dest}. Freien Pfad wählen oder --force angeben.")
    if dest.resolve().is_relative_to(RESOURCES.resolve()):
        raise ValueError("Das Ziel muss außerhalb von resources liegen.")
    source = render_banner(read_sources(), package_name(metadata), version,
                           package_client_series(metadata)).decode("utf-8-sig")
    fallback = b""
    if fallback_enabled(metadata):
        fallback = FALLBACK.read_bytes() if FALLBACK.is_file() else b""
        if not fallback:
            print(f"Hinweis: {FALLBACK.name} fehlt. Das Paket hat keine Ersatzwerte.", file=sys.stderr)
    code = embed(source, args.config.read_bytes(), fallback)
    with tempfile.TemporaryDirectory(prefix="moe-calculator-build-") as tmp:
        staged = Path(tmp)
        module = staged / ENTRY
        module.parent.mkdir(parents=True)
        module.write_bytes(code.encode("utf-8"))
        (staged / "meta.xml").write_bytes(metadata)
        for name in ASSETS:
            target = staged / "res" / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(RESOURCES / name, target)
        command = [sys.executable, "-I", "-S", "-B", "-X", "utf8",
                   str(COMPILER), "compile", str(staged), str(dest)]
        if args.force:
            command.append("--force")
        subprocess.run(command, check=True)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, SyntaxError, subprocess.CalledProcessError) as exc:
        sys.exit(str(exc))
