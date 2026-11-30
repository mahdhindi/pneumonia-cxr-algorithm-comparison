# edit_v1.py
def edit(weight, bias):
    """Return the edited final-layer weights and bias."""
    new_weight = weight.copy()
    new_weight *= 0.25

    pneumonia_high = [
        2004, 1764, 768, 789, 1813, 1739, 104, 584, 1017, 1628,
        2031, 820, 268, 339, 1902, 926, 269, 629, 1338, 242,
    ]
    normal_high = [
        136, 1385, 499, 1249, 1399, 1808, 1171, 384, 1878, 73,
        781, 712, 1823, 1894, 565, 1269, 811, 1631, 1044, 97,
    ]

    new_weight[pneumonia_high] += 0.4
    new_weight[normal_high] -= 0.4
    new_bias = 0.25 * bias - 3.0
    return new_weight, new_bias
