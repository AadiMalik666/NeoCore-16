; Group 14 - Program 3 Optimized (Option 4) using self-designed INC
DATA 128: 154, 155, 25, 9, 309, 60, 25, 7
    LDI R1, 128       ; src pointer
    LDI R2, 167       ; dst pointer
    LDI R3, 8         ; count
    LDI R4, 1         ; hoisted constant 1
LOOP3_OPT:
    LDX R0, R1
    STX R0, R2
    INC R1            ; src += 1 using self-designed INC
    SUB R2, R4        ; dst -= 1
    SUB R3, R4        ; count -= 1
    JNZ LOOP3_OPT
    ST R0, 251        ; mem[251] = last copied element (7)
    HLT
