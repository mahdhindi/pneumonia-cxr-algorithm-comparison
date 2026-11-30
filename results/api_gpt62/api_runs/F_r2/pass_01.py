# weights_diag_v1.py
import numpy as np

def make_weights():
    """Return the six deterministic float32 parameter arrays."""
    w = np.zeros((16, 1, 5, 5), dtype=np.float32)
    b = np.zeros(16, dtype=np.float32)
    v = np.zeros((32, 16, 3, 3), dtype=np.float32)
    a = np.zeros(32, dtype=np.float32)
    f = np.zeros((32, 4, 4), dtype=np.float32)

    def unit(x):
        x = np.asarray(x, dtype=np.float32)
        return x / x.sum()

    def blur(taps):
        t = unit(taps)
        return np.outer(t, t)

    def ridge_bank(radius):
        y, x = np.mgrid[-radius:radius+1, -radius:radius+1]
        lines = []
        ridges = []
        for i, d in enumerate((y-x, y+x, y, x)):
            line = unit(d == 0)
            # Diagonals use the off-diagonal flanks. For axial lines
            # compare with the two parallel rows/columns at the extremes.
            flank = unit(np.abs(d) >= (2 if i < 2 else radius))
            lines.append(line)
            ridges.append(line - flank)
        return lines, ridges

    g = blur([1, 4, 6, 4, 1])
    s = blur([1, 2, 1])
    y, x = np.mgrid[-2:3, -2:3]

    w[0, 0] = g
    w[1, 0] = -g
    b[1] = 1.0

    for i, d in ((2, x), (4, y)):
        # Smooth along the edge while differencing across it.
        cross = y if i == 2 else x
        taper = 3 - np.abs(cross)
        k = unit((d > 0) * taper) - unit((d < 0) * taper)
        w[i, 0] = k
        w[i+1, 0] = -k

    _, ridges5 = ridge_bank(2)
    for j, k in enumerate(ridges5):
        w[6+j, 0] = k

    rad = np.maximum(np.abs(x), np.abs(y))
    spot = unit(g * (rad <= 1)) - unit(rad == 2)
    fine = np.asarray((x == 0) & (y == 0), np.float32)
    fine -= unit(np.abs(x) + np.abs(y) == 1)
    w[10, 0], w[11, 0] = spot, -spot
    w[12, 0], w[13, 0] = fine, -fine
    w[14, 0] = g
    w[15, 0] = g
    b[14], b[15] = -0.28, -0.52

    # h0 is a local upper envelope; 1-h1 is a local lower envelope.
    v[0, 0] = s
    v[1, 1] = -s
    a[1] = 1.0
    for out, hinge, center, width in (
        (2, 14, 0.28, 0.19),
        (3, 15, 0.52, 0.23),
    ):
        # width - |u-center| = width-center + u - 2*(u-center)_+
        v[out, 0] = s
        v[out, hinge] = -2*s
        a[out] = width - center
    for out, threshold in ((4, 0.32), (5, 0.62)):
        v[out, 1] = -s
        a[out] = 1.0 - threshold

    v[6, 0] = s
    v[6, 1] = s
    a[6] = -1.0
    v[7, 0] = s
    v[7, 14] = -s

    lines3, ridges3 = ridge_bank(1)
    for j in range(4):
        v[8+j, 6+j] = s
        v[12+j, 0] = ridges3[j]
        v[12+j, 6+j] = 0.65 * lines3[j]

    cy, cx = np.mgrid[-1:2, -1:2]
    center3 = np.asarray((cx == 0) & (cy == 0), np.float32)
    dog = center3 - unit((cx != 0) | (cy != 0))
    v[16, 0] = dog
    v[17, 0] = -dog
    for out, inp in ((18, 10), (19, 11), (20, 12), (21, 13)):
        v[out, inp] = s
    v[22, 2:4] = s
    v[23, 4:6] = s

    v[24, 0] = dog
    v[24, 2:6] = -0.18*s
    v[25, 12:14] = s
    v[25, 6:10] = -0.12*s
    v[26, 6:10] = 0.5*s
    v[26, 12:14] = -0.6*s

    # floor - 0.36 - 0.8*(upper-floor) - 0.22*step_activity
    v[27, 1] = -1.8*s
    v[27, 0] = -0.8*s
    v[27, 2:6] = -0.22*s
    a[27] = 1.8 - 0.36

    for out, d in ((28, cx), (30, cy)):
        k = unit(d == 1) - unit(d == -1)
        v[out, 0] = k
        v[out+1, 0] = -k

    lung = unit([[0, 0, 0, 0],
                 [.06, .23, .21, .06],
                 [.08, .16, .12, .08],
                 [0, 0, 0, 0]])
    ribs = unit([[0, 0, 0, 0],
                 [.16, .12, .12, .16],
                 [.14, .08, .08, .14],
                 [0, 0, 0, 0]])

    for out, strength in ((2, -7), (3, 4), (4, 5), (5, -5),
                          (24, 4), (25, 4), (27, 2)):
        f[out] = strength * lung
    for out, strength in ((12, -3), (13, -3), (14, -3), (15, -2.5)):
        f[out] = strength * ribs

    gain = 2.5
    return {
        "conv1.weight": w,
        "conv1.bias": b,
        "conv2.weight": v,
        "conv2.bias": a,
        "fc.weight": (gain*f).reshape(1, 512),
        "fc.bias": np.array([-0.60*gain], dtype=np.float32),
    }
