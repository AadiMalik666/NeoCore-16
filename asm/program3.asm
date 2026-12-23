; Group 14 - Program 3 (Option 4: Copy array to addresses 160-167 in reverse order)
DATA 128: 154, 155, 25, 9, 309, 60, 25, 7
    LDI R1, 128       ; R1 = src pointer (128..135)
    LDI R2, 167       ; R2 = dst pointer (167..160)
    LDI R3, 8         ; R3 = count
LOOP3:
    LDX R0, R1        ; R0 = mem[src]
    STX R0, R2        ; mem[dst] = R0
    LDI R4, 1
    ADD R1, R4        ; src += 1
    SUB R2, R4        ; dst -= 1
    SUB R3, R4        ; count -= 1
    JNZ LOOP3
    ST R0, 251        ; mem[251] = last copied element (7)
    HLT
