; Group 14 - Program 2 Optimized (Option 4: Sum of first N=9 even numbers)
; 3x loop unrolling (3 passes of 3 additions) reduces loop control overhead
    LDI R0, 0         ; R0 = sum
    LDI R1, 2         ; R1 = current even number
    LDI R2, 2         ; R2 = step (2)
    LDI R3, 3         ; R3 = N/3 = 3 passes
    LDI R4, 1         ; R4 = 1
LOOP2_OPT:
    ADD R0, R1
    ADD R1, R2
    ADD R0, R1
    ADD R1, R2
    ADD R0, R1
    ADD R1, R2
    SUB R3, R4
    JNZ LOOP2_OPT
    ST R0, 250        ; mem[250] = 90
    HLT
