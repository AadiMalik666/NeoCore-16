; Group 14 - Extra-Instruction Demo: NOT rd (Invert every bit of rd)
    LDI R1, 0x0F      ; R1 = 15 (0x000F)
    NOT R1            ; R1 = 65520 (0xFFF0)
    ST R1, 210        ; mem[210] = 65520
    HLT
