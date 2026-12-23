"""
Group parameters and Section B roster from the CSL-327 Project Brief.
Calculates a, b, T, K, assigned extra instruction, program options, N, and M.
"""

from dataclasses import dataclass

S = 5  # Project key given in the brief

EXTRA_INSTRUCTION_TABLE = [
    ("MUL", "register", "rd = rd * rs (costs 3 cycles)"),
    ("SHL", "immediate", "Shift rd left by n bits"),
    ("AND", "register", "rd = rd AND rs"),
    ("XOR", "register", "rd = rd XOR rs"),
    ("ADDI", "immediate", "rd = rd + value"),
    ("SWAP", "register", "Exchange rd and rs"),
    ("NOT", "register_single", "Invert every bit of rd"),
]

PROGRAM_2_NAMES = {
    0: "Sum of the numbers 1 to N",
    1: "N * 7 by repeated addition",
    2: "2 to the power N by repeated doubling",
    3: "The N-th Fibonacci number (1, 1, 2, 3, 5, ...)",
    4: "Sum of the first N even numbers (2 + 4 + ...)",
}

PROGRAM_3_NAMES = {
    0: "Sum of the array",
    1: "Largest element",
    2: "Smallest element",
    3: "Count of elements equal to 25",
    4: "Copy the array to addresses 160-167 in reverse order",
}

# Section B Groups from CA-Lab-Project-Brief-Section-B-18112026-095626am (1).docx
SECTION_B_GROUPS = {
    0: ("Worked Example (Brief)", [("Example Member 1", "00-000000-200"), ("Example Member 2", "00-000000-300")]),
    1: ("Group 1", [("Aaima bint E Basit", "01-134242-001"), ("Yusra Yasin", "01-134242-138")]),
    2: ("Group 2", [("Shaariff Mujtaba", "01-134242-112"), ("Laiba Tahir", "01-134242-057")]),
    3: ("Group 3", [("Mansour Fakhri", "01-134251-109"), ("Usman Tariq", "01-168262-016")]),
    4: ("Group 4", [("Sardar Mutahar Ali", "01-134242-111"), ("Abdullah Akram", "01-134251-008")]),
    5: ("Group 5", [("Zaryab", "01-134242-144"), ("Rana Bilal", "01-134242-157")]),
    6: ("Group 6", [("Muhammad Absaar Munawar", "01-134242-070")]),
    7: ("Group 7", [("Aliza Ibrar", "01-134242-019"), ("Sadia Arshad", "01-134242-108")]),
    8: ("Group 8", [("Humna Sajid", "01-134242-052"), ("Unzish Maira", "01-134242-133")]),
    9: ("Group 9", [("Mustafa Noman", "01-134242-081"), ("Hamid Sultan", "01-134242-048")]),
    10: ("Group 10", [("Yasir Moeez", "01-134242-137"), ("Saad Malik", "01-134242-089")]),
    11: ("Group 11", [("Shameer", "01-134242-115"), ("Aayan", "01-134242-066")]),
    12: ("Group 12", [("Noor ul Hassan", "01-134242-106"), ("M. Talha Saeed", "01-134242-094")]),
    13: ("Group 13", [("Arooj Arshad", "01-134242-026"), ("Hafsa Naveed", "01-134242-047")]),
    14: ("Group 14", [("Abdul Ahad Razaq", "01-134242-154"), ("Muhammad Zia Ullah", "01-134242-155")]),
    15: ("Group 15", [("Sadiq Aslam", "01-134242-091"), ("Bilawal", "01-134242-036")]),
    16: ("Group 16", [("Wali", "01-134242-007"), ("Junaid", "01-134242-061")]),
    17: ("Group 17", [("Muhammad Hamdan", "01-134242-078"), ("Mahad Malik", "01-134242-084")]),
    18: ("Group 18", [("Ali Ahmed Khan", "01-134242-016"), ("M. Ammar Abdullah", "01-134242-073")]),
    19: ("Group 19", [("Syed Umair", "01-134242-124"), ("Saad Shahzad Khan", "01-134242-090")]),
    20: ("Group 20", [("Maryam Khan", "01-134242-064")]),
    21: ("Group 21", [("Muhammad Uzair Khan", "01-134242-098"), ("Muhammad Abdullah", "01-134261-058")]),
    22: ("Group 22", [("Abdul Ahad", "01-134232-003")]),
    23: ("Group 23", [("M. Danyal Jamil", "01-134242-037"), ("M. Hamid", "01-134242-051")]),
}


@dataclass
class GroupConfig:
    group_number: int
    group_name: str
    members: list[tuple[str, str]]
    a: int
    b: int
    s: int
    t: int
    k: int
    extra_row: int
    extra_mnemonic: str
    extra_format: str
    extra_desc: str
    self_mnemonic: str
    prog2_option: int
    prog3_option: int
    loop_n: int
    mem_cost_m: int


def _last_three_digits(enrollment: str) -> int:
    digits = "".join(ch for ch in enrollment if ch.isdigit())
    return int(digits[-3:])


def get_group_config(group_number: int = 1, self_mnemonic: str = "INC") -> GroupConfig:
    if group_number not in SECTION_B_GROUPS:
        raise ValueError(f"Unknown group number {group_number}. Choose 0 (example) or 1..23.")

    group_name, members = SECTION_B_GROUPS[group_number]
    a = _last_three_digits(members[0][1])
    b = _last_three_digits(members[1][1]) if len(members) > 1 else a + 50
    t = a + b + S
    k = t % 16
    extra_row = t % 7
    extra_mnemonic, extra_format, extra_desc = EXTRA_INSTRUCTION_TABLE[extra_row]
    prog2_option = t % 5
    prog3_option = (t + b) % 5
    loop_n = 5 + (a % 6)
    mem_cost_m = 2 + (b % 3)

    return GroupConfig(
        group_number=group_number,
        group_name=group_name,
        members=members,
        a=a,
        b=b,
        s=S,
        t=t,
        k=k,
        extra_row=extra_row,
        extra_mnemonic=extra_mnemonic,
        extra_format=extra_format,
        extra_desc=extra_desc,
        self_mnemonic=self_mnemonic,
        prog2_option=prog2_option,
        prog3_option=prog3_option,
        loop_n=loop_n,
        mem_cost_m=mem_cost_m,
    )


def create_custom_config(
    group_number: int,
    member1_name: str,
    member1_enroll: str,
    member2_name: str = "",
    member2_enroll: str = "",
    self_mnemonic: str = "INC",
) -> GroupConfig:
    """Build a GroupConfig from user-entered names and enrollment numbers."""
    members = [(member1_name.strip() or "Member 1", member1_enroll.strip())]
    a = _last_three_digits(member1_enroll)
    if member2_enroll.strip():
        members.append((member2_name.strip() or "Member 2", member2_enroll.strip()))
        b = _last_three_digits(member2_enroll)
    else:
        b = a + 50

    t = a + b + S
    k = t % 16
    extra_row = t % 7
    extra_mnemonic, extra_format, extra_desc = EXTRA_INSTRUCTION_TABLE[extra_row]
    return GroupConfig(
        group_number=group_number,
        group_name=f"Group {group_number}",
        members=members,
        a=a,
        b=b,
        s=S,
        t=t,
        k=k,
        extra_row=extra_row,
        extra_mnemonic=extra_mnemonic,
        extra_format=extra_format,
        extra_desc=extra_desc,
        self_mnemonic=self_mnemonic,
        prog2_option=t % 5,
        prog3_option=(t + b) % 5,
        loop_n=5 + (a % 6),
        mem_cost_m=2 + (b % 3),
    )
