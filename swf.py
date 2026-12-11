"""Compiles the card film card/*.hx with Haxe into resources/gui/flash/marks-of-excellence-calculator/.

The font is Inter SemiBold (Google Font, SIL OFL 1.1) from the Windows font folder or --font.
Haxe is not versioned: the folder in HAXE under wotmod-helper/_tools/vendor, or --haxe.
How to get the tools and change the film: AGENTS.md. Reads sources and font, writes only card.swf.
"""
import argparse
import hashlib
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "card"
OUT = HERE / "resources" / "gui" / "flash" / "marks-of-excellence-calculator" / "card.swf"
HAXE = HERE.parents[1] / "wotmod-helper" / "_tools" / "vendor" / "haxe-4.3.7" / "haxe.exe"
FONT = "Inter-SemiBold.ttf"
# Inter 3.019: another release changes glyphs and metrics (see AGENTS.md).
FONT_SHA256 = "b0b540e69bf6717016e33874670e09acf4bffc2ca3f4c1cf174a4ff696308c65"
# SWF 11 like the client's films. Haxe names the boot class after the output file, so the file is
# always card.swf: the same sources give the same bytes.
OPTIONS = ("-swf-version", "10.2", "-D", "dontWaitStage", "--dce", "full",
           "--macro", "addMetadata('@:build(Root.build())', 'flash.Boot')")
# An empty import (ImportAssets2) from gfxfontlib.swf binds the client's font library, as in the
# client's films (e.g. crosshairControls.swf). Card.hx takes $FieldFont and $TitleFont from it for
# the theme "classic".
FONTLIB = b"gfxfontlib.swf\0\x01\x00\x00\x00"
# Nominal stage size only: in the game the film covers the screen unscaled and moveTo places the
# card, so neither place nor size of the card depend on it.
SIZE = (464, 464)


def find_font(path=None):
    if path:
        return Path(path)
    for folder in (os.environ.get("WINDIR", r"C:\Windows") + r"\Fonts",
                   os.environ.get("LOCALAPPDATA", "") + r"\Microsoft\Windows\Fonts"):
        if (Path(folder) / FONT).is_file():
            return Path(folder) / FONT
    raise ValueError("%s nicht gefunden (Google Fonts, Familie Inter). Pfad mit --font angeben." % FONT)


def import_fontlib(data):
    """The compressed film with the import of gfxfontlib.swf after its first tags (FileAttributes,
    SetBackgroundColor, DefineSceneAndFrameLabelData), where the client's films have it."""
    body = zlib.decompress(data[8:])
    pos = (5 + 4 * (body[0] >> 3) + 7) // 8 + 4
    while True:
        head = struct.unpack("<H", body[pos:pos + 2])[0]
        code, size, skip = head >> 6, head & 0x3F, 2
        if size == 0x3F:
            size, skip = struct.unpack("<I", body[pos + 2:pos + 6])[0], 6
        if code not in (69, 9, 86):
            break
        pos += skip + size
    tag = struct.pack("<HI", 71 << 6 | 0x3F, len(FONTLIB)) + FONTLIB
    body = body[:pos] + tag + body[pos:]
    return data[:4] + struct.pack("<I", len(body) + 8) + zlib.compress(body, 9)


def compile_card(haxe, font, main="Card", size=SIZE, extra=None, fontlib=True):
    """Bytes of card.swf from card/*.hx and the font, built in an empty folder. preview.py passes
    its own main class, stage size and sources ({file name: Haxe source}) and no font library:
    Ruffle has none to import."""
    if hashlib.sha256(font.read_bytes()).hexdigest() != FONT_SHA256:
        raise ValueError("%s ist nicht Inter 3.019 (SHA-256 weicht ab)." % font)
    with tempfile.TemporaryDirectory(prefix="moe-card-") as tmp:
        work = Path(tmp)
        for source in SOURCE.glob("*.hx"):
            shutil.copyfile(source, work / source.name)
        shutil.copyfile(font, work / FONT)
        for name, text in (extra or {}).items():
            (work / name).write_text(text, encoding="utf-8")
        out = work / "card.swf"
        # 50 frames per second like lobby.swf and battle.swf: the folding is smooth.
        header = "swf-header=%d:%d:50:000000" % size
        subprocess.run([str(haxe), "-cp", str(work), "-main", main, *OPTIONS, "-D", header, "-swf",
                        str(out)], check=True, cwd=work)
        data = out.read_bytes()
    if data[:4] != b"CWS\x0b":
        raise ValueError("Haxe hat keinen komprimierten SWF-11-Film erzeugt.")
    return import_fontlib(data) if fontlib else data


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--font", help="Pfad zu %s (Standard: Windows-Schriftordner)" % FONT)
    parser.add_argument("--haxe", type=Path, default=HAXE, help="Pfad zu haxe.exe")
    args = parser.parse_args()
    if not args.haxe.is_file():
        raise ValueError("Haxe fehlt: %s (siehe AGENTS.md)." % args.haxe)
    data = compile_card(args.haxe, find_font(args.font))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_bytes(data)
    print("%s: %d Bytes, SHA-256 %s" % (OUT.name, len(data), hashlib.sha256(data).hexdigest()))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        sys.exit(str(exc))
