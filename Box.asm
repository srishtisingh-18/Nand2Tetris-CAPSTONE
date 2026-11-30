// Box.asm  --  Capstone, Nand to Tetris
// Roll 2501010361   K = 61
//
// While ANY key is pressed -> black box. Key released -> box disappears.
//
// Box geometry (from K = 61):
//   start row = K              = 61
//   height    = 20 rows        (rows 61 .. 80)
//   width     = 16*((K mod 4)+1) = 16*2 = 32 pixels = 2 words
//   left edge = column 0
//
// First word address = SCREEN + 32*61 = 16384 + 1952 = 18336
//
// Variables (RAM): color = 16, addr = 17, rows = 18

(LOOP)
    @KBD
    D=M
    @PRESSED
    D;JNE           // key pressed -> go set black
    @color
    M=0             // no key -> white (0000...)
    @DRAW
    0;JMP
(PRESSED)
    @color
    M=-1            // key pressed -> black (1111...)

(DRAW)
    @18336          // SCREEN + 32*61
    D=A
    @addr
    M=D             // addr = first word of row 61
    @20
    D=A
    @rows
    M=D             // rows = 20 left to paint

(ROWLOOP)
    @color
    D=M             // D = colour to paint
    @addr
    A=M
    M=D             // word 0 of this row
    A=A+1
    M=D             // word 1  (2 words = 32 pixels)

    @32
    D=A
    @addr
    M=D+M           // addr = addr + 32  -> next row

    @rows
    M=M-1
    D=M
    @ROWLOOP
    D;JGT           // more rows? repeat

    @LOOP
    0;JMP           // forever
