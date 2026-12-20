#!/usr/bin/env python3
"""Tuxenstein app icon: a pastel penguin with a snowball in an ice-cave wall.

Writes data/icons/tuxenstein.svg and the hicolor PNGs (rendered with ImageMagick
"convert"). Original work, CC0 1.0.
"""
import subprocess
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data" / "icons"
SIZES = (16, 22, 24, 32, 48, 64, 128, 256, 512)

SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="128" height="128">
  <rect x="6" y="6" width="116" height="116" rx="26" fill="#d4eeff" stroke="#5aa6e0" stroke-width="5"/>
  <g stroke="#a9d3f0" stroke-width="2" fill="none">
    <path d="M10 40 H118 M10 66 H118 M10 92 H118"/>
    <path d="M40 10 V40 M80 10 V40 M24 40 V66 M64 40 V66 M104 40 V66 M40 66 V92 M88 66 V92"/>
  </g>
  <path d="M16 9 L23 26 L30 9 Z M48 9 L54 22 L60 9 Z M96 9 L104 28 L112 9 Z" fill="#ffffff" stroke="#7cc6fe" stroke-width="2" stroke-linejoin="round"/>
  <ellipse cx="64" cy="114" rx="40" ry="5" fill="#000000" opacity="0.12"/>
  <ellipse cx="50" cy="111" rx="12" ry="5" fill="#ffa62b" stroke="#e07b00" stroke-width="2.5"/>
  <ellipse cx="78" cy="111" rx="12" ry="5" fill="#ffa62b" stroke="#e07b00" stroke-width="2.5"/>
  <ellipse cx="34" cy="80" rx="8" ry="20" transform="rotate(18 34 80)" fill="#3b4060" stroke="#262a40" stroke-width="2.5"/>
  <path d="M64 30 C88 30 96 54 96 76 C96 98 82 108 64 108 C46 108 32 98 32 76 C32 54 40 30 64 30 Z" fill="#3b4060" stroke="#262a40" stroke-width="2.5"/>
  <path d="M64 58 C80 58 86 70 86 84 C86 98 76 104 64 104 C52 104 42 98 42 84 C42 70 48 58 64 58 Z" fill="#fffdf7"/>
  <ellipse cx="55" cy="53" rx="11" ry="13" fill="#fffdf7"/>
  <ellipse cx="73" cy="53" rx="11" ry="13" fill="#fffdf7"/>
  <path d="M47 46 L60 49 M81 46 L68 49" stroke="#1d1d2c" stroke-width="3" stroke-linecap="round"/>
  <ellipse cx="56" cy="55" rx="4.5" ry="5.5" fill="#1d1d2c"/><ellipse cx="72" cy="55" rx="4.5" ry="5.5" fill="#1d1d2c"/>
  <circle cx="57.5" cy="53" r="1.8" fill="#ffffff"/><circle cx="73.5" cy="53" r="1.8" fill="#ffffff"/>
  <ellipse cx="47" cy="65" rx="5" ry="3.2" fill="#ff8fab" opacity="0.7"/><ellipse cx="81" cy="65" rx="5" ry="3.2" fill="#ff8fab" opacity="0.7"/>
  <path d="M56 63 Q64 58 72 63 Q68 71 64 72 Q60 71 56 63 Z" fill="#ffb627" stroke="#e07b00" stroke-width="2" stroke-linejoin="round"/>
  <path d="M40 72 Q64 80 88 72 L86 80 Q64 87 42 80 Z" fill="#7cc6fe" stroke="#3a86ff" stroke-width="2"/>
  <ellipse cx="96" cy="78" rx="8" ry="18" transform="rotate(-40 96 78)" fill="#3b4060" stroke="#262a40" stroke-width="2.5"/>
  <circle cx="106" cy="64" r="11" fill="#ffffff" stroke="#7cc6fe" stroke-width="3"/>
  <circle cx="102" cy="60" r="3" fill="#e8f6ff"/>
</svg>
"""


def main() -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    svg = DATA / "tuxenstein.svg"
    svg.write_text(SVG, encoding="utf-8")
    for size in SIZES:
        out = DATA / "hicolor" / f"{size}x{size}" / "apps" / "tuxenstein.png"
        out.parent.mkdir(parents=True, exist_ok=True)
        density = max(72, size * 72 * 2 // 128)
        subprocess.run(["convert", "-background", "none", "-density", str(density), str(svg),
                        "-resize", f"{size}x{size}", "-strip", f"PNG32:{out}"], check=True)
    print("icons written to", DATA)


if __name__ == "__main__":
    main()
