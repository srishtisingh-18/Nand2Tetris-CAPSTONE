#!/usr/bin/env python3
"""
Hack Assembler  --  Nand to Tetris Capstone
Name  : (your name)
Roll  : 2501010361      K = 61      K mod 3 = 1

Extra feature (K mod 3 == 2 in the original brief):
    Print a WARNING if the same label is written twice.

Usage:
    python assembler.py Prog.asm          # writes Prog.hack next to it
    python assembler.py Prog.asm out.hack # custom output name

How it works (two readings of the file):
    Pass 1: strip comments/blank lines, and record where each (LABEL) is.
            A label points to the number of the NEXT real instruction.
            Labels do not produce any machine code.
    Pass 2: turn every real line into 16 bits.
            A-instruction  @value  ->  0 + 15-bit binary value
            C-instruction  dest=comp;jump -> 111 + a + cccccc + ddd + jjj
            A new variable name gets the next free RAM address: 16, 17, 18 ...
"""

import sys

# ---------------------------------------------------------------- tables
COMP = {
    # a = 0
    "0":   "0101010", "1":   "0111111", "-1":  "0111010",
    "D":   "0001100", "A":   "0110000", "!D":  "0001101",
    "!A":  "0110001", "-D":  "0001111", "-A":  "0110011",
    "D+1": "0011111", "A+1": "0110111", "D-1": "0001110",
    "A-1": "0110010", "D+A": "0000010", "D-A": "0010011",
    "A-D": "0000111", "D&A": "0000000", "D|A": "0010101",
    # a = 1  (same operations, but using M instead of A)
    "M":   "1110000", "!M":  "1110001", "-M":  "1110011",
    "M+1": "1110111", "M-1": "1110010", "D+M": "1000010",
    "D-M": "1010011", "M-D": "1000111", "D&M": "1000000",
    "D|M": "1010101",
}

DEST = {
    "":    "000", "M":   "001", "D":   "010", "MD":  "011",
    "A":   "100", "AM":  "101", "AD":  "110", "AMD": "111",
}

JUMP = {
    "":    "000", "JGT": "001", "JEQ": "010", "JGE": "011",
    "JLT": "100", "JNE": "101", "JLE": "110", "JMP": "111",
}

# Predefined symbols of the Hack platform
SYMBOLS = {
    "SP": 0, "LCL": 1, "ARG": 2, "THIS": 3, "THAT": 4,
    "SCREEN": 16384, "KBD": 24576,
}
for i in range(16):
    SYMBOLS["R%d" % i] = i


# ---------------------------------------------------------------- helpers
def clean(line):
    """Remove comment and all whitespace from one source line."""
    if "//" in line:
        line = line[:line.index("//")]
    return "".join(line.split())


def is_number(text):
    return text.isdigit()


# ---------------------------------------------------------------- pass 1
def first_pass(lines):
    """
    Returns (instructions, symbols).
    instructions: list of (source_line_number, cleaned_text) -- real code only
    symbols     : dict with predefined symbols + labels
    Extra feature: warns when a label is defined more than once.
    """
    symbols = dict(SYMBOLS)
    labels_seen = {}          # label -> line number where first defined
    instructions = []

    for number, raw in enumerate(lines, start=1):
        text = clean(raw)
        if text == "":
            continue                                   # blank / comment only

        if text.startswith("(") and text.endswith(")"):
            label = text[1:-1]
            if label in labels_seen:
                # ---- EXTRA FEATURE (K mod 3 == 2 in the original brief): duplicate label warning
                print("Warning: line %d: label '%s' already defined on line %d "
                      "(keeping the first one)"
                      % (number, label, labels_seen[label]), file=sys.stderr)
            else:
                labels_seen[label] = number
                symbols[label] = len(instructions)     # next instruction no.
        else:
            instructions.append((number, text))

    return instructions, symbols


# ---------------------------------------------------------------- pass 2
def translate_a(text, symbols, state):
    """@value / @symbol  ->  16-bit string."""
    name = text[1:]
    if is_number(name):
        value = int(name)
    else:
        if name not in symbols:                        # new variable
            symbols[name] = state["next_var"]
            state["next_var"] += 1
        value = symbols[name]
    return format(value, "016b")


def translate_c(text):
    """dest=comp;jump  ->  16-bit string."""
    dest, jump = "", ""
    comp = text
    if "=" in comp:
        dest, comp = comp.split("=", 1)
    if ";" in comp:
        comp, jump = comp.split(";", 1)
    return "111" + COMP[comp] + DEST[dest] + JUMP[jump]


def second_pass(instructions, symbols):
    state = {"next_var": 16}
    out = []
    for number, text in instructions:
        if text.startswith("@"):
            out.append(translate_a(text, symbols, state))
        else:
            out.append(translate_c(text))
    return out


# ---------------------------------------------------------------- main
def assemble(source_path, output_path):
    with open(source_path) as f:
        lines = f.read().splitlines()

    instructions, symbols = first_pass(lines)
    machine = second_pass(instructions, symbols)

    with open(output_path, "w") as f:
        f.write("\n".join(machine) + "\n")
    print("Assembled %d instructions -> %s" % (len(machine), output_path))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python assembler.py Prog.asm [Prog.hack]")
        sys.exit(1)
    src = sys.argv[1]
    dst = sys.argv[2] if len(sys.argv) > 2 else (
        src[:-4] + ".hack" if src.endswith(".asm") else src + ".hack")
    assemble(src, dst)
