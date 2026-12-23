; Group 14 - Program 1: a=154, b=155 at addresses 128, 129
; Store a+b at 200 and a-b at 201
DATA 128: 154, 155
    LD R1, 128        ; R1 = a (154)
    LD R2, 129        ; R2 = b (155)
    MOV R3, R1        ; R3 = a
    ADD R3, R2        ; R3 = a + b (309)
    ST R3, 200        ; mem[200] = 309
    SUB R1, R2        ; R1 = a - b (65535 / -1 in 16-bit)
    ST R1, 201        ; mem[201] = 65535
    HLT
