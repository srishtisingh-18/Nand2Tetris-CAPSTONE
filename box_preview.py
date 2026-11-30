#!/usr/bin/env python3
"""
box_preview.py -- preview helper for the capstone (Roll 2501010361, K = 61)

Runs a .hack program on a tiny Hack CPU simulator and saves the 512x256 screen
as a PNG, once with NO key pressed and once with a key pressed.
Uses only the Python standard library.

NOTE: this is only a quick check. The screenshots for the report must still be
taken from the official CPU Emulator.

Usage:
    python box_preview.py                 # uses Box.hack
    python box_preview.py Other.hack
Output:
    preview_no_key.png, preview_key_pressed.png
"""

import struct
import sys
import zlib

SCREEN, KBD = 16384, 24576
MAX_STEPS = 50000


def to_signed(v):
    v &= 0xFFFF
    return v - 65536 if v & 0x8000 else v


def run(program, key):
    """Run the program for MAX_STEPS instructions with `key` held; return RAM."""
    ram = [0] * 32768
    ram[KBD] = key
    A = D = pc = 0
    for _ in range(MAX_STEPS):
        if pc >= len(program):
            break
        ins = program[pc]
        if ins >> 15 == 0:                       # A-instruction
            A = ins
            pc += 1
            continue
        a, c = (ins >> 12) & 1, (ins >> 6) & 63
        d, j = (ins >> 3) & 7, ins & 7
        y = to_signed(ram[A]) if a else to_signed(A)
        x = to_signed(D)
        table = {
            0b101010: 0,      0b111111: 1,      0b111010: -1,
            0b001100: x,      0b110000: y,      0b001101: ~x,
            0b110001: ~y,     0b001111: -x,     0b110011: -y,
            0b011111: x + 1,  0b110111: y + 1,  0b001110: x - 1,
            0b110010: y - 1,  0b000010: x + y,  0b010011: x - y,
            0b000111: y - x,  0b000000: x & y,  0b010101: x | y,
        }
        out = to_signed(table[c])
        old_a = A
        if d & 1:
            ram[old_a] = out & 0xFFFF            # M  (uses A *before* update)
        if d & 2:
            D = out & 0xFFFF
        if d & 4:
            A = out & 0xFFFF
        jump = (j & 4 and out < 0) or (j & 2 and out == 0) or (j & 1 and out > 0)
        pc = A if jump else pc + 1
    return ram


def write_png(path, ram):
    """Save screen memory (256 rows x 512 px, bit 1 = black) as a PNG."""
    rows = bytearray()
    for r in range(256):
        rows.append(0)                           # PNG filter: none
        line = bytearray(64)                     # 512 px / 8
        for w in range(32):
            word = ram[SCREEN + r * 32 + w]
            for bit in range(16):                # LSB = leftmost pixel
                if word >> bit & 1:
                    x = w * 16 + bit
                    line[x // 8] |= 0x80 >> (x % 8)
        rows += bytes(b ^ 0xFF for b in line)    # PNG 1-bit: 1 = white, so invert
    def chunk(tag, data):
        body = tag + data
        return (struct.pack(">I", len(data)) + body +
                struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))
    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", 512, 256, 1, 0, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(rows))) +
           chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def summary(ram):
    black = [(r, w) for r in range(256) for w in range(32)
             if ram[SCREEN + r * 32 + w] == 0xFFFF]
    if not black:
        return "nothing drawn"
    rows = sorted({b[0] for b in black})
    cols = sorted({b[1] for b in black})
    return "rows %d-%d (%d rows), words %s (%d px wide)" % (
        rows[0], rows[-1], len(rows), cols, len(cols) * 16)


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "Box.hack"
    with open(path) as f:
        prog = [int(line, 2) for line in f.read().split()]
    for name, key in (("no_key", 0), ("key_pressed", 65)):
        ram = run(prog, key)
        write_png("preview_%s.png" % name, ram)
        print("%-12s -> preview_%s.png : %s" % (name, name, summary(ram)))
