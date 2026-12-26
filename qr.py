"""A QR code for a short link: version 4 (33 x 33), error correction L, up to 78 bytes."""
SIZE, DATA, CHECK = 33, 80, 20  # modules a side; codewords of data and of error correction

EXP, LOG = [1], {1: 0}  # powers of 2 in the field QR codes use
for _power in range(1, 510):
    _next = EXP[-1] * 2
    EXP.append(_next ^ 0x11D if _next > 255 else _next)
    LOG.setdefault(EXP[-1], _power)


def times(a, b):
    return EXP[LOG[a] + LOG[b]] if a and b else 0


def check_words(data):
    """The Reed-Solomon codewords for the data."""
    generator = [1]
    for i in range(CHECK):
        generator = [a ^ times(b, EXP[i]) for a, b in zip(generator + [0], [0] + generator)]
    rest = data + [0] * CHECK
    for i in range(len(data)):
        lead = rest[i]
        for j, g in enumerate(generator):
            rest[i + j] ^= times(g, lead)
    return rest[-CHECK:]


def codewords(text):
    raw = text.encode()
    if len(raw) > DATA - 2:
        raise ValueError("the link is too long for this QR code")
    bits = f"0100{len(raw):08b}" + "".join(f"{b:08b}" for b in raw) + "0000"
    data = [int(bits[i:i + 8], 2) for i in range(0, len(bits), 8)]
    data += [(0xEC, 0x11)[i % 2] for i in range(DATA - len(data))]
    return data + check_words(data)


def matrix(text):
    """Rows of booleans, True for a dark module."""
    grid = [[None] * SIZE for _ in range(SIZE)]

    def square(row, col, rings):
        """Rings around a centre: True where the ring is dark."""
        reach = len(rings) - 1
        for r in range(-reach, reach + 1):
            for c in range(-reach, reach + 1):
                if 0 <= row + r < SIZE and 0 <= col + c < SIZE:
                    grid[row + r][col + c] = rings[max(abs(r), abs(c))]

    for row, col in ((3, 3), (3, SIZE - 4), (SIZE - 4, 3)):
        square(row, col, (True, True, False, True, False))
    square(26, 26, (True, False, True))
    for i in range(8, SIZE - 8):
        grid[6][i] = grid[i][6] = i % 2 == 0

    # Level L with mask 0, and the check bits that go with it, written twice.
    form = [bit == "1" for bit in "111011111000100"]
    around = [(8, 0), (8, 1), (8, 2), (8, 3), (8, 4), (8, 5), (8, 7), (8, 8), (7, 8), (5, 8), (4, 8), (3, 8), (2, 8), (1, 8), (0, 8)]
    split = [(SIZE - 1 - i, 8) for i in range(7)] + [(8, SIZE - 8 + i) for i in range(8)]
    for places in (around, split):
        for (row, col), bit in zip(places, form):
            grid[row][col] = bit
    grid[SIZE - 8][8] = True

    # The data runs up and down in columns two wide, from the right, around all of the above.
    bits = iter("".join(f"{word:08b}" for word in codewords(text)))
    up = True
    for right in (*range(SIZE - 1, 6, -2), 5, 3, 1):
        for row in range(SIZE - 1, -1, -1) if up else range(SIZE):
            for col in (right, right - 1):
                if grid[row][col] is None:
                    grid[row][col] = (next(bits, "0") == "1") != ((row + col) % 2 == 0)
        up = not up
    return grid
