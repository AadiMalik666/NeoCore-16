; Group 14 - Program 2 (Option 4: Sum of the first N even numbers), N = 9
; Result (2 + 4 + ... + 18 = 90) stored at address 250
    LDI R0, 0         ; R0 = sum
    LDI R1, 2         ; R1 = current even number
    LDI R2, 2         ; R2 = step (2)
    LDI R3, 9         ; R3 = N (counter = 9)
    LDI R4, 1         ; R4 = 1
LOOP2:
    ADD R0, R1        ; sum += even
    ADD R1, R2        ; next even
    SUB R3, R4        ; counter -= 1
    JNZ LOOP2
    ST R0, 250        ; mem[250] = 90
    HLT
