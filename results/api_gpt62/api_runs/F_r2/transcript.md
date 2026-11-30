## USER (prompt, 17 images attached)

This is the same task as below (including the 16 attached example images), with one difference. You may run up to **20 practice forward passes** before you submit your final weights. A practice pass works like this: you send me a complete weights file; I run your network once, with no training, on 256 practice images of children who are NOT in the scoring set (each pass uses the next 256 of 782 practice images, cycling). I send back:

1. AUROC, accuracy, sensitivity, specificity and the mean P(pneumonia) for each class;
2. a per-image table of practice-image id, true label and your network's P(pneumonia);
3. **CHANNEL DIAGNOSTICS**: for each of the 16 conv1 channels and each of the 32 conv2 channels, its mean activation on normal and on pneumonia images, its *separation* (the AUROC of that channel's mean activation on its own: 0.5 means it does not tell the classes apart, above 0.5 means it is higher on pneumonia, below 0.5 higher on normal), and the share of images on which it is *silent* (zero everywhere). For each conv2 channel you also get its mean contribution to the logit (its 16 fc weights times its 16 grid-cell values) on normal and on pneumonia images.

The diagnostics are there so you can debug your own design, the way an engineer debugs a hand-built detector: find filters that are silent or saturated, filters that respond to the wrong thing, channels whose contribution to the logit has the wrong sign, and channels that carry no signal. You will never see the practice images themselves (only the 16 attached examples).

Rules for the practice passes:
- Every change to the weights must be one you design and can explain (for example "conv2 channel 7 is silent on 100 % of images because its bias is too negative, so I raise it to …", or "conv1 filter 3 separates the classes in the wrong direction, so I flip the sign of its fc weights"). Do not run any optimisation, gradient estimation, finite differences, random search or automated loop over the practice outputs.
- Do not set weights by fitting them to the reported numbers: no weight may be computed as a formula of the per-image scores or of the diagnostic statistics (for example, setting each fc weight proportional to its channel's separation is not allowed). Use the diagnostics to decide *what* to fix, then design the fix.
- Keep a change only if it helps, as you judge from the practice results.
- Say "PRACTICE PASS n" with each file you want run, and "FINAL" with the file to be scored. The scoring set is used exactly once, on the FINAL file.
- With your FINAL file, list every pass you used and what you changed and why.

---

You will write, by hand, every weight of a small convolutional neural network that detects pneumonia in frontal chest X-rays. No training of any kind will happen: no loss function, no gradients, no optimisation, no tools, and no feedback other than the practice passes (scores and channel diagnostics) described above. Your weights will be loaded exactly as you write them and scored once on X-rays you will never see, including X-rays from a different hospital.

## What you can look at

Attached are 16 labelled example X-rays: 8 NORMAL and 8 PNEUMONIA (the label is in each file name; `examples_contact_sheet.png` shows all 16 together). Each one is exactly what the network receives as input. Use them to see what the inputs look like (brightness, contrast, where the lungs sit in the frame, what pneumonia looks like at this resolution) and design your weights from that, together with any medical, radiological and image-processing knowledge you have. Do not try to fit weights to these 16 images numerically; they are examples to look at, not training data.

## How every image is prepared before it reaches the network

1. The original X-ray (any size or aspect ratio) is converted to single-channel grayscale, 8-bit.
2. It is padded to a square with black (value 0) bars, centred, on the shorter side.
3. The square is resized to 224 × 224 pixels.
4. The network receives it as values in [0, 1]: 0 = black, 1 = white.

No augmentation, flipping or cropping is applied at scoring time.

## The network (PyTorch, exactly as it will run)

```python
class WrittenCNN(nn.Module):
    def __init__(self):
        super().__init__()
        self.conv1 = nn.Conv2d(1, 16, 5, stride=2, padding=2)    # zero padding
        self.conv2 = nn.Conv2d(16, 32, 3, stride=1, padding=1)   # zero padding
        self.pool = nn.AdaptiveAvgPool2d(4)
        self.fc = nn.Linear(512, 1)

    def forward(self, g):                          # g: [B, 1, 224, 224], values in [0, 1]
        h = F.max_pool2d(F.relu(self.conv1(g)), 2) # [B, 16, 56, 56]
        h = F.max_pool2d(F.relu(self.conv2(h)), 2) # [B, 32, 28, 28]
        h = self.pool(h)                            # [B, 32, 4, 4]: the mean over a 4 x 4 grid of 7 x 7 cells
        h = torch.flatten(h, 1)                     # [B, 512]; index = channel * 16 + row * 4 + col
        return self.fc(h)                           # logit; P(pneumonia) = sigmoid(logit)
```

Parameter shapes (5,569 numbers in total):

| name | shape |
|---|---|
| conv1.weight | [16, 1, 5, 5] |
| conv1.bias | [16] |
| conv2.weight | [32, 16, 3, 3] |
| conv2.bias | [32] |
| fc.weight | [1, 512] |
| fc.bias | [1] |

Conventions: conv weights are [out_channel, in_channel, kernel_row, kernel_col]; PyTorch convolution is cross-correlation (no kernel flip). Row 0 of the 4 × 4 grid is the top of the image; column 0 is the image's left side, which by radiographic convention is the patient's right.

## How your weights will be scored

Primary metric: AUROC. Also reported: accuracy at P = 0.5, sensitivity (pneumonia recall) and specificity (normal recall). Your network will be compared with the same architecture trained by gradient descent and with larger trained networks, on held-out X-rays and on X-rays from a different hospital.

## What to send back

One Python file, and nothing else in a code block:

```python
# weights_diag_vN.py  (or weights_diag_final.py)
import numpy as np
import math

def make_weights():
    """Return {name: array} with exactly the shapes above."""
    ...
    return {
        "conv1.weight": ..., "conv1.bias": ...,
        "conv2.weight": ..., "conv2.bias": ...,
        "fc.weight": ..., "fc.bias": ...,
    }
```

Rules for the file: it may import only `numpy` and `math`; it must not read or write files, use the network, or use random numbers (every value must follow from a formula or constant you chose); it must return exactly the six arrays above.

Before the code, explain in plain language: what you saw in the example images that shaped your design, what each conv1 filter detects, what each conv2 channel combines, which 4 × 4 grid cells and channels the final layer weighs and why, and how you set the bias. Then give your own prediction of the AUROC you expect.

## ASTRA (turn 0)

PRACTICE PASS 1

In examples 03 and 10, parts of the lung fields look relatively bright *between* ribs. In normals such as 04 and 08, there are darker intercostal spaces and fairly crisp, continuous rib outlines. But brightness alone looks unreliable: pneumonia example 09 has substantial dark lung, and normal example 14 isn't uniformly dark. My starting design therefore asks two questions separately: **how bright are the local intensity floors, and how much of the local contrast looks like an elongated rib rather than a patch?**

**Conv1 filters** (zero-based):

- **0, 1:** smoothed intensity and its complement. Max pooling the complement lets conv2 recover a local *minimum* rather than just a maximum.
- **2, 3:** left-to-right intensity steps of opposite signs. **4, 5:** top-to-bottom steps of opposite signs.
- **6, 7, 8, 9:** bright ridges running down-right, down-left, horizontally, and vertically, respectively. Each compares a line to its two flanks.
- **10, 11:** a compact bright spot and a compact dark spot, comparing a weighted center to a surrounding ring. **12, 13:** finer bright and dark spots, comparing one pixel to its four immediate neighbors.
- **14, 15:** the same smoothed intensity as filter 0, but with thresholds of 0.28 and 0.52. These allow conv2 to distinguish mid-gray tissue from both black padding and very bright anatomy.

**Conv2 channels:**

| Channels | Design |
|---|---|
| 0, 1 | Neighborhood averages of the upper and lower intensity envelopes. |
| 2, 3 | Soft gray-level bands centered on 0.28 and 0.52: darker aerated-lung candidate and brighter tissue candidate. |
| 4, 5 | Lower-envelope excess above 0.32 and 0.62. Subtracting their pooled outputs makes the density score stop growing on very white tissue. |
| 6, 7 | Local upper-minus-lower envelope range; upper-envelope brightness clipped at 0.28. These are probes for contrast and nonblack support. |
| 8–11 | Neighborhood averages of the four fine ridge orientations, in conv1 order. |
| 12–15 | The same four orientations at a coarser scale, reinforced by fine ridges aligned along the candidate line. |
| 16, 17 | Coarse bright and dark patches relative to their surround. |
| 18, 19 | Neighborhood averages of the compact bright and dark spots. |
| 20, 21 | Neighborhood averages of the finest bright and dark spots. |
| 22, 23 | Unsigned left/right and up/down step activity. |
| 24 | A coarse bright patch with a penalty for strong steps, to favor patchiness over a single anatomical boundary. |
| 25 | Fine spot activity in excess of a fine ridge penalty. |
| 26 | Fine ridge activity with a fine spot penalty, a probe for the opposite morphology. |
| 27 | Elevated lower-envelope intensity with penalties for local range and strong steps: a smooth-bright-tissue candidate. |
| 28–31 | Coarse right-bright, left-bright, bottom-bright, and top-bright steps. These probe larger anatomical interfaces separately from the fine edge channels. |

**Readout:** I use only grid rows 1 and 2 initially. For density and patchiness I emphasize the inner columns, but give the image-right lower inner cell less weight because of the heart. For rib evidence I shift more weight to the lateral columns. Channels 3, 4, 24, 25 and 27 vote toward pneumonia; 2, 5 and 12–15 vote against it. Channel 5 is a saturation correction, not a claim that very bright tissue is protective. The other channels have zero FC weight for this pass so their diagnostics can be inspected without every speculative feature affecting the score.

The bias is a rough offset for the positive baseline from ordinary mid-gray tissue; the common gain changes the score spread but not the ranking. Neither is calibrated. My prediction for this first pass is **AUROC about 0.75** on practice, with considerable uncertainty, particularly under a change of hospital.

```python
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
```

## USER

OK: api_runs/F_r2/pass_01.py -> 5,569 parameters, all shapes correct, all finite.
  conv1.weight   (16, 1, 5, 5)    min -1.0000  max +1.0000  mean +0.0050
  conv1.bias     (16,)            min -0.5200  max +1.0000  mean +0.0125
  conv2.weight   (32, 16, 3, 3)   min -1.0000  max +1.0000  mean +0.0023
  conv2.bias     (32,)            min -1.0000  max +1.4400  mean +0.0662
  fc.weight      (1, 512)         min -4.0250  max +2.8750  mean -0.0220
  fc.bias        (1,)             min -1.5000  max -1.5000  mean -1.5000
PRACTICE PASS 1/20  (n=256 practice images; label 1 = PNEUMONIA)
AUROC 0.6890 | accuracy 0.6719 | sensitivity 0.8377 | specificity 0.1846
mean P(pneumonia): pneumonia images 0.7435, normal images 0.6530
practice_image_id,label,p_pneumonia
P03118,1,0.9086
P03891,1,0.7442
P02974,1,0.7377
P00698,0,0.8486
P01548,0,0.8685
P03352,1,0.7076
P05696,1,0.8711
P02353,1,0.4815
P01763,0,0.7134
P02163,1,0.8667
P00775,0,0.6660
P02179,1,0.9137
P05811,0,0.6814
P04437,1,0.4996
P01654,0,0.5745
P02053,1,0.7496
P03514,1,0.9134
P03434,1,0.8729
P01287,0,0.8113
P03126,1,0.8639
P01915,0,0.7023
P05775,1,0.5305
P05570,1,0.7842
P05057,1,0.7156
P00760,0,0.7220
P04940,1,0.9000
P04256,1,0.4278
P04906,1,0.2742
P03664,1,0.3981
P04954,1,0.1405
P04078,1,0.8143
P05269,1,0.6586
P00952,0,0.2090
P05809,0,0.9160
P04939,1,0.3103
P04495,1,0.5729
P05821,1,0.9497
P01172,0,0.7265
P03015,1,0.8372
P00821,0,0.6804
P01401,0,0.8253
P03024,1,0.8897
P05105,1,0.7942
P01118,0,0.6214
P03846,1,0.8987
P00665,0,0.5126
P05240,1,0.8791
P02183,1,0.6710
P03027,1,0.7873
P01570,0,0.9576
P02533,1,0.8067
P04609,1,0.9398
P04970,1,0.7515
P03860,1,0.6325
P04499,1,0.8779
P03304,1,0.9324
P02531,1,0.6957
P04468,1,0.0834
P02397,1,0.8432
P01128,0,0.5364
P00628,0,0.4783
P02682,1,0.8798
P03858,1,0.7863
P03894,1,0.8909
P05130,1,0.9009
P02273,1,0.6991
P03242,1,0.7212
P04835,1,0.9363
P04814,1,0.8072
P04432,1,0.7656
P03028,1,0.8984
P05226,1,0.8493
P05127,1,0.2743
P04079,1,0.9360
P04955,1,0.7811
P02180,1,0.6049
P04501,1,0.0538
P02504,1,0.9007
P02300,1,0.8497
P04836,1,0.3765
P02743,1,0.8219
P03244,1,0.8314
P04126,1,0.2357
P04443,1,0.7115
P05516,1,0.7549
P03025,1,0.9456
P01360,0,0.6018
P03317,1,0.3714
P02339,1,0.9227
P02973,1,0.4025
P04947,1,0.0685
P00729,0,0.6974
P01931,0,0.7801
P03355,1,0.8330
P04447,1,0.8186
P02554,1,0.9507
P04451,1,0.0373
P03036,1,0.9216
P00862,0,0.2221
P02408,1,0.9280
P05672,1,0.9450
P05738,1,0.9506
P05369,1,0.7977
P03319,1,0.8639
P00816,0,0.6254
P01533,0,0.9105
P01735,0,0.5019
P03639,1,0.9391
P05586,1,0.8917
P00679,0,0.5380
P04490,1,0.9516
P01047,0,0.8187
P02052,1,0.4981
P03026,1,0.9038
P02191,1,0.9443
P05208,1,0.9507
P02797,1,0.9221
P03782,1,0.7191
P00638,0,0.4603
P05808,0,0.9413
P04904,1,0.1220
P02152,1,0.9562
P01972,1,0.9096
P03839,1,0.4408
P03632,1,0.9364
P04483,1,0.3387
P02362,1,0.6504
P02368,1,0.9419
P05807,1,0.7880
P03072,1,0.7160
P03181,1,0.7898
P02272,1,0.9178
P05358,1,0.9280
P01963,1,0.9336
P02207,1,0.8971
P04467,1,0.8903
P02911,1,0.9413
P01109,0,0.4933
P00861,0,0.8458
P03354,1,0.3980
P02033,1,0.2114
P01381,0,0.2622
P00802,0,0.8231
P03294,1,0.9129
P00858,0,0.6914
P04936,1,0.9587
P02777,1,0.9489
P02555,1,0.9267
P02185,1,0.5260
P02080,1,0.3559
P01678,0,0.7378
P01119,0,0.7379
P01032,0,0.7414
P04867,1,0.8330
P00866,0,0.4436
P03929,1,0.8252
P04602,1,0.8968
P03392,1,0.6991
P04128,1,0.8486
P04438,1,0.9386
P05806,1,0.9278
P03269,1,0.8080
P05654,1,0.8999
P05161,1,0.9099
P01388,0,0.5981
P00687,0,0.7592
P01658,0,0.5980
P04907,1,0.9541
P02383,1,0.7039
P02630,1,0.5766
P02752,1,0.8968
P03017,1,0.8353
P01252,0,0.6895
P04309,1,0.1039
P04909,1,0.9502
P01801,0,0.6709
P05408,1,0.8397
P05318,1,0.5198
P03263,1,0.9201
P04260,1,0.4070
P02912,1,0.9024
P04638,1,0.5293
P04158,1,0.0762
P00728,0,0.6068
P04989,1,0.2425
P04449,1,0.8846
P04258,1,0.7288
P03014,1,0.9246
P02681,1,0.9381
P05422,1,0.2502
P02359,1,0.9519
P01707,0,0.8555
P01856,0,0.2486
P05773,1,0.9426
P01978,1,0.8975
P00855,0,0.8374
P04621,1,0.8731
P01023,0,0.5370
P01126,0,0.6543
P03013,1,0.8859
P03533,1,0.9014
P04969,1,0.6886
P01513,0,0.4815
P01950,0,0.7696
P05442,1,0.5448
P05026,1,0.6266
P01444,0,0.3371
P02184,1,0.8356
P03182,1,0.8995
P05375,1,0.5758
P01543,0,0.6797
P02503,1,0.2881
P00746,0,0.8277
P04905,1,0.6458
P04496,1,0.7968
P00797,0,0.5532
P04068,1,0.8256
P01662,0,0.5501
P02776,1,0.8935
P01122,0,0.7334
P03122,1,0.8113
P02392,1,0.8587
P05745,1,0.6225
P01314,0,0.4863
P02270,1,0.8787
P03349,1,0.9176
P01274,0,0.5261
P03034,1,0.9703
P02454,1,0.3963
P01235,0,0.8367
P05460,1,0.6214
P05121,1,0.9738
P04431,1,0.7133
P05569,1,0.8040
P02954,1,0.8602
P03116,1,0.9556
P05794,1,0.9459
P02396,1,0.7604
P02034,1,0.9394
P02763,1,0.8118
P01686,0,0.4995
P04081,1,0.1876
P01862,0,0.7115
P02953,1,0.9646
P05374,1,0.8121
P00791,0,0.8032
P04440,1,0.7008
P03413,1,0.6635
P05818,1,0.9315
P03083,1,0.9196
P04067,1,0.7895
P04990,1,0.6735
P01635,0,0.6677
P03634,1,0.8808
P03198,1,0.8828
P03303,1,0.9049

CHANNEL DIAGNOSTICS (same practice images; label 1 = PNEUMONIA)
separation = AUROC of that channel's mean activation alone (0.5 = no separation; above 0.5 = higher on pneumonia, below 0.5 = higher on normal). silent = share of images where the channel is 0 everywhere.
conv1 (after ReLU + max-pool, mean over the whole 56x56 map):
channel,mean_normal,mean_pneumonia,separation,silent
conv1.0,0.4300,0.3391,0.191,0.00
conv1.1,0.6238,0.6981,0.776,0.00
conv1.2,0.0324,0.0217,0.081,0.00
conv1.3,0.0319,0.0206,0.067,0.00
conv1.4,0.0392,0.0276,0.070,0.00
conv1.5,0.0403,0.0282,0.067,0.00
conv1.6,0.0157,0.0100,0.066,0.00
conv1.7,0.0155,0.0098,0.067,0.00
conv1.8,0.0242,0.0172,0.074,0.00
conv1.9,0.0166,0.0119,0.141,0.00
conv1.10,0.0194,0.0137,0.083,0.00
conv1.11,0.0191,0.0131,0.069,0.00
conv1.12,0.0147,0.0103,0.091,0.00
conv1.13,0.0143,0.0097,0.080,0.00
conv1.14,0.2202,0.1678,0.242,0.00
conv1.15,0.0789,0.0565,0.284,0.00
conv2 (after ReLU + max-pool + 4x4 average, mean over the 16 cells); logit_* = this channel's mean contribution to the logit (its 16 fc weights x its 16 cell values) per class:
channel,mean_normal,mean_pneumonia,separation,silent,logit_normal,logit_pneumonia
conv2.0,0.4672,0.3655,0.173,0.00,+0.0000,+0.0000
conv2.1,0.4429,0.3601,0.205,0.00,+0.0000,+0.0000
conv2.2,0.0248,0.0226,0.386,0.00,-0.5734,-0.4901
conv2.3,0.0741,0.0602,0.212,0.00,+1.0233,+0.9968
conv2.4,0.1720,0.1342,0.288,0.00,+2.5344,+2.8100
conv2.5,0.0269,0.0201,0.345,0.01,-0.3260,-0.4265
conv2.6,0.0667,0.0466,0.064,0.00,+0.0000,+0.0000
conv2.7,0.2188,0.1790,0.142,0.00,+0.0000,+0.0000
conv2.8,0.0204,0.0130,0.067,0.00,+0.0000,+0.0000
conv2.9,0.0201,0.0127,0.067,0.00,+0.0000,+0.0000
conv2.10,0.0328,0.0238,0.081,0.00,+0.0000,+0.0000
conv2.11,0.0221,0.0153,0.122,0.00,+0.0000,+0.0000
conv2.12,0.0479,0.0316,0.057,0.00,-0.4251,-0.3199
conv2.13,0.0475,0.0313,0.054,0.00,-0.4174,-0.3165
conv2.14,0.0582,0.0428,0.081,0.00,-0.3105,-0.2388
conv2.15,0.0371,0.0275,0.155,0.00,-0.3019,-0.2777
conv2.16,0.0397,0.0291,0.085,0.00,+0.0000,+0.0000
conv2.17,0.0392,0.0276,0.076,0.00,+0.0000,+0.0000
conv2.18,0.0254,0.0180,0.077,0.00,+0.0000,+0.0000
conv2.19,0.0248,0.0173,0.070,0.00,+0.0000,+0.0000
conv2.20,0.0189,0.0133,0.088,0.00,+0.0000,+0.0000
conv2.21,0.0181,0.0125,0.083,0.00,+0.0000,+0.0000
conv2.22,0.0790,0.0513,0.067,0.00,+0.0000,+0.0000
conv2.23,0.1005,0.0721,0.068,0.00,+0.0000,+0.0000
conv2.24,0.0174,0.0139,0.177,0.00,+0.1273,+0.1071
conv2.25,0.0259,0.0182,0.095,0.00,+0.2912,+0.2095
conv2.26,0.0247,0.0165,0.070,0.00,+0.0000,+0.0000
conv2.27,0.1185,0.1032,0.377,0.00,+0.6127,+0.7917
conv2.28,0.0595,0.0401,0.081,0.00,+0.0000,+0.0000
conv2.29,0.0597,0.0399,0.069,0.00,+0.0000,+0.0000
conv2.30,0.0672,0.0509,0.123,0.00,+0.0000,+0.0000
conv2.31,0.0679,0.0519,0.160,0.00,+0.0000,+0.0000
fc.bias -1.5000

## ASTRA (turn 1)

PRACTICE PASS 2

I’m changing **only the readout** to test whether loss of rib and edge definition is a better ranking signal than brightness. In pass 1, the two coarse diagonal-ridge channels (12 and 13) each ranked normals above pneumonia images about 94% of the time using their whole-image means. Local range (6) and unsigned steps (22 and 23) agreed. By contrast, the mid-gray and spot channels (3, 24 and 25) contributed *more* to the mean pneumonia logit on normals. I’m dropping those votes rather than reversing them: a spot response can come from a vessel, rib or noise, not necessarily an opacity.

The convolutional bank is unchanged. Conv1 measures intensity and its complement (0–1), signed steps (2–5), diagonal and axial ridges (6–9), bright/dark spots at two scales (10–13), and thresholded intensity (14–15). Conv2 measures intensity envelopes, gray bands, thresholds and range (0–7); fine and reinforced coarse ridges (8–15); patches and spots (16–21); unsigned steps (22–23); patch, spot, ridge and smooth-bright responses with contrast penalties (24–27); and coarse signed steps (28–31).

**New FC design:** I give all 16 cells equal weight, so the readout tests the same spatial average that showed separation. The mean of channels 12 and 13 is the primary cue; channel 6 and the mean of 22 and 23 are secondary checks that don't require a particular rib orientation. All vote toward *normal* when strong. The positive bias sets a contrast reference rather than a disease prevalence: as a design scale, a ridge of contrast \(1/8\) present over a third of the field gives a mean response of \(1/24\). I use \(1/16\) as the reference for the less orientation-selective range and step cues. An image at those three reference levels has logit zero.

I expect **practice AUROC around 0.93**. The key uncertainty is whether the whole-field signal measures lung detail or differences in framing and acquisition. An improvement on practice would not resolve that cross-hospital question.

```python
# weights_diag_v2.py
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

    v[0, 0] = s
    v[1, 1] = -s
    a[1] = 1.0
    for out, hinge, center, width in (
        (2, 14, 0.28, 0.19),
        (3, 15, 0.52, 0.23),
    ):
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

    v[27, 1] = -1.8*s
    v[27, 0] = -0.8*s
    v[27, 2:6] = -0.22*s
    a[27] = 1.8 - 0.36

    for out, d in ((28, cx), (30, cy)):
        k = unit(d == 1) - unit(d == -1)
        v[out, 0] = k
        v[out+1, 0] = -k

    # Equal votes from the two mirror orientations within each pair.
    # Each 4x4 grid sums to its whole-field coefficient.
    field = np.full((4, 4), 1.0/16.0, dtype=np.float32)
    f[12] = -24.0 * field
    f[13] = -24.0 * field
    f[6] = -16.0 * field
    f[22] = -4.0 * field
    f[23] = -4.0 * field

    bias = 48.0/24.0 + 16.0/16.0 + 8.0/16.0
    return {
        "conv1.weight": w,
        "conv1.bias": b,
        "conv2.weight": v,
        "conv2.bias": a,
        "fc.weight": f.reshape(1, 512),
        "fc.bias": np.array([bias], dtype=np.float32),
    }
```

## USER

OK: api_runs/F_r2/pass_02.py -> 5,569 parameters, all shapes correct, all finite.
  conv1.weight   (16, 1, 5, 5)    min -1.0000  max +1.0000  mean +0.0050
  conv1.bias     (16,)            min -0.5200  max +1.0000  mean +0.0125
  conv2.weight   (32, 16, 3, 3)   min -1.0000  max +1.0000  mean +0.0023
  conv2.bias     (32,)            min -1.0000  max +1.4400  mean +0.0662
  fc.weight      (1, 512)         min -1.5000  max +0.0000  mean -0.1406
  fc.bias        (1,)             min +3.5000  max +3.5000  mean +3.5000
PRACTICE PASS 2/20  (n=256 practice images; label 1 = PNEUMONIA)
AUROC 0.9353 | accuracy 0.8594 | sensitivity 0.8513 | specificity 0.8852
mean P(pneumonia): pneumonia images 0.6577, normal images 0.3541
practice_image_id,label,p_pneumonia
P02896,1,0.6719
P01036,0,0.4264
P02571,1,0.4114
P03637,1,0.6028
P01677,0,0.2408
P03859,1,0.4932
P02569,1,0.8386
P04159,1,0.8045
P02584,1,0.6866
P04290,1,0.7101
P03270,1,0.7126
P02873,1,0.6834
P04072,1,0.6133
P02132,1,0.8148
P05469,1,0.3328
P05028,1,0.7901
P03893,1,0.3642
P05587,1,0.6081
P04607,1,0.6802
P05241,1,0.8233
P00701,0,0.4640
P02267,1,0.7619
P02583,1,0.5782
P00661,0,0.2627
P02888,1,0.6476
P02987,1,0.7639
P01294,0,0.3750
P05793,1,0.5708
P03336,1,0.7597
P05239,1,0.8216
P01211,0,0.2034
P03730,1,0.9092
P03322,1,0.5962
P04339,1,0.5347
P02073,1,0.5476
P04452,1,0.7856
P02679,1,0.6944
P01984,1,0.5367
P03271,1,0.7622
P01883,0,0.2140
P04120,1,0.5885
P05126,1,0.8084
P01922,0,0.3281
P04088,1,0.2256
P01474,0,0.2454
P02169,1,0.6963
P01736,0,0.2707
P01783,0,0.3917
P05717,1,0.7408
P04637,1,0.7453
P01997,1,0.2082
P05106,1,0.7180
P01250,0,0.3027
P05125,1,0.8128
P02952,1,0.7682
P03665,1,0.7824
P01206,0,0.3487
P03725,1,0.7290
P01794,0,0.2263
P00620,0,0.4746
P00856,0,0.3874
P01728,0,0.2432
P04868,1,0.4547
P05517,1,0.7414
P01304,0,0.3158
P01479,0,0.3876
P04778,1,0.7330
P02081,1,0.8498
P03845,1,0.7926
P01279,0,0.4489
P04338,1,0.7050
P01313,0,0.6102
P02038,1,0.5255
P04105,1,0.8517
P03320,1,0.7803
P02268,1,0.7775
P04073,1,0.7258
P03438,1,0.6558
P01404,0,0.5274
P03840,1,0.7202
P05616,1,0.5840
P03372,1,0.8928
P05805,1,0.7065
P02095,1,0.7941
P00753,0,0.2181
P04066,1,0.2913
P03857,1,0.7924
P04341,1,0.5074
P03223,1,0.4930
P00639,0,0.3483
P01483,0,0.4713
P02784,1,0.7768
P04082,1,0.5095
P01821,0,0.4881
P04505,1,0.6648
P02556,1,0.7199
P05029,1,0.7933
P04834,1,0.5997
P04816,1,0.5598
P05304,1,0.8131
P02100,1,0.7563
P04952,1,0.7426
P02842,1,0.5550
P05494,1,0.7116
P02874,1,0.7201
P05737,1,0.5772
P04606,1,0.6335
P04257,1,0.6269
P05634,1,0.6874
P01028,0,0.1971
P04209,1,0.6966
P04815,1,0.7644
P03022,1,0.6614
P03295,1,0.7473
P04497,1,0.7443
P01342,0,0.2555
P03849,1,0.5231
P05209,1,0.6653
P00745,0,0.2591
P01035,0,0.4308
P02561,1,0.5112
P01422,0,0.2218
P02364,1,0.6763
P04938,1,0.7169
P05242,1,0.7146
P03316,1,0.8178
P05548,1,0.5927
P02913,1,0.6560
P03121,1,0.6947
P05030,1,0.8153
P01502,0,0.3595
P01300,0,0.2488
P00663,0,0.6176
P02916,1,0.8088
P05412,1,0.8198
P02645,1,0.8038
P04991,1,0.6010
P04311,1,0.4695
P01819,0,0.3392
P04259,1,0.5319
P02988,1,0.3554
P03856,1,0.6603
P01611,0,0.2724
P00946,0,0.5254
P00770,0,0.5258
P05612,1,0.6860
P05243,1,0.8550
P01258,0,0.2935
P04127,1,0.6546
P04968,1,0.5537
P05585,1,0.2491
P02181,1,0.5164
P05160,1,0.7980
P00954,0,0.6207
P03245,1,0.6159
P01013,0,0.4119
P04125,1,0.6899
P02369,1,0.6621
P03638,1,0.8055
P02384,1,0.2843
P05518,1,0.7229
P03848,1,0.3966
P02026,1,0.5608
P03196,1,0.6047
P04070,1,0.7056
P03779,1,0.4827
P01690,0,0.2514
P00803,0,0.2988
P04064,1,0.7486
P05128,1,0.6193
P04951,1,0.7730
P02570,1,0.4440
P04157,1,0.7375
P04279,1,0.8263
P05059,1,0.4351
P01681,0,0.2897
P01403,0,0.3731
P01615,0,0.1682
P02898,1,0.7032
P01010,0,0.5721
P04953,1,0.6821
P02619,1,0.6124
P05554,1,0.6042
P04779,1,0.6453
P02917,1,0.5129
P03669,1,0.7448
P03636,1,0.7878
P02680,1,0.5098
P03371,1,0.8538
P04069,1,0.5732
P03728,1,0.7537
P01660,0,0.3836
P00863,0,0.3478
P04435,1,0.6835
P05245,1,0.7385
P04210,1,0.4671
P03023,1,0.6537
P03847,1,0.6428
P05583,1,0.4494
P02074,1,0.7223
P04207,1,0.7379
P02644,1,0.8334
P01117,0,0.3767
P02512,1,0.7472
P04448,1,0.7635
P02965,1,0.4913
P04233,1,0.4869
P00648,0,0.3381
P05819,1,0.5907
P03453,1,0.8637
P03726,1,0.7454
P04608,1,0.6107
P04280,1,0.6187
P05210,1,0.3868
P00654,0,0.3854
P01522,0,0.3151
P04445,1,0.7752
P03663,1,0.7397
P01490,0,0.4207
P05207,1,0.3789
P03114,1,0.4285
P05251,1,0.7578
P00747,0,0.3476
P05356,1,0.7829
P03729,1,0.4326
P02494,1,0.8365
P02532,1,0.5101
P03781,1,0.7104
P02407,1,0.7858
P03370,1,0.6414
P05635,1,0.6854
P02509,1,0.3526
P03350,1,0.7779
P02076,1,0.7825
P05810,0,0.4973
P02778,1,0.4636
P03458,1,0.6970
P03068,1,0.7260
P01396,0,0.2417
P01145,0,0.2718
P05774,1,0.3975
P00695,0,0.4437
P04080,1,0.6369
P03662,1,0.6111
P05718,1,0.7695
P05642,1,0.6785
P01675,0,0.2140
P05740,1,0.4794
P02182,1,0.8171
P03115,1,0.7950
P04160,1,0.6306
P04387,1,0.5924
P03495,1,0.7823
P04430,1,0.7980
P04489,1,0.7497
P01928,0,0.2618

CHANNEL DIAGNOSTICS (same practice images; label 1 = PNEUMONIA)
separation = AUROC of that channel's mean activation alone (0.5 = no separation; above 0.5 = higher on pneumonia, below 0.5 = higher on normal). silent = share of images where the channel is 0 everywhere.
conv1 (after ReLU + max-pool, mean over the whole 56x56 map):
channel,mean_normal,mean_pneumonia,separation,silent
conv1.0,0.4243,0.3348,0.202,0.00
conv1.1,0.6300,0.7028,0.769,0.00
conv1.2,0.0331,0.0220,0.081,0.00
conv1.3,0.0324,0.0211,0.071,0.00
conv1.4,0.0393,0.0279,0.077,0.00
conv1.5,0.0409,0.0289,0.089,0.00
conv1.6,0.0159,0.0102,0.076,0.00
conv1.7,0.0156,0.0100,0.077,0.00
conv1.8,0.0243,0.0175,0.076,0.00
conv1.9,0.0168,0.0120,0.142,0.00
conv1.10,0.0195,0.0139,0.088,0.00
conv1.11,0.0192,0.0134,0.078,0.00
conv1.12,0.0148,0.0104,0.096,0.00
conv1.13,0.0144,0.0098,0.079,0.00
conv1.14,0.2154,0.1644,0.237,0.00
conv1.15,0.0759,0.0544,0.279,0.00
conv2 (after ReLU + max-pool + 4x4 average, mean over the 16 cells); logit_* = this channel's mean contribution to the logit (its 16 fc weights x its 16 cell values) per class:
channel,mean_normal,mean_pneumonia,separation,silent,logit_normal,logit_pneumonia
conv2.0,0.4617,0.3613,0.188,0.00,+0.0000,+0.0000
conv2.1,0.4365,0.3557,0.216,0.00,+0.0000,+0.0000
conv2.2,0.0255,0.0232,0.384,0.00,+0.0000,+0.0000
conv2.3,0.0751,0.0606,0.194,0.00,+0.0000,+0.0000
conv2.4,0.1671,0.1304,0.279,0.00,+0.0000,+0.0000
conv2.5,0.0255,0.0189,0.340,0.02,+0.0000,+0.0000
conv2.6,0.0672,0.0471,0.072,0.00,-1.0750,-0.7534
conv2.7,0.2181,0.1783,0.169,0.00,+0.0000,+0.0000
conv2.8,0.0207,0.0132,0.073,0.00,+0.0000,+0.0000
conv2.9,0.0203,0.0130,0.076,0.00,+0.0000,+0.0000
conv2.10,0.0331,0.0241,0.080,0.00,+0.0000,+0.0000
conv2.11,0.0225,0.0156,0.115,0.00,+0.0000,+0.0000
conv2.12,0.0489,0.0321,0.065,0.00,-1.1735,-0.7707
conv2.13,0.0483,0.0319,0.070,0.00,-1.1589,-0.7658
conv2.14,0.0590,0.0436,0.086,0.00,+0.0000,+0.0000
conv2.15,0.0382,0.0278,0.150,0.00,+0.0000,+0.0000
conv2.16,0.0406,0.0295,0.086,0.00,+0.0000,+0.0000
conv2.17,0.0399,0.0282,0.080,0.00,+0.0000,+0.0000
conv2.18,0.0256,0.0182,0.078,0.00,+0.0000,+0.0000
conv2.19,0.0249,0.0176,0.080,0.00,+0.0000,+0.0000
conv2.20,0.0190,0.0135,0.088,0.00,+0.0000,+0.0000
conv2.21,0.0182,0.0126,0.081,0.00,+0.0000,+0.0000
conv2.22,0.0805,0.0524,0.068,0.00,-0.3221,-0.2098
conv2.23,0.1012,0.0734,0.084,0.00,-0.4046,-0.2935
conv2.24,0.0180,0.0141,0.161,0.00,+0.0000,+0.0000
conv2.25,0.0259,0.0184,0.088,0.00,+0.0000,+0.0000
conv2.26,0.0250,0.0168,0.073,0.00,+0.0000,+0.0000
conv2.27,0.1145,0.0998,0.368,0.00,+0.0000,+0.0000
conv2.28,0.0605,0.0405,0.082,0.00,+0.0000,+0.0000
conv2.29,0.0604,0.0404,0.077,0.00,+0.0000,+0.0000
conv2.30,0.0673,0.0511,0.132,0.00,+0.0000,+0.0000
conv2.31,0.0676,0.0520,0.165,0.00,+0.0000,+0.0000
fc.bias +3.5000

## ASTRA (turn 2)

PRACTICE PASS 3

I’m keeping the pass-2 texture readout and adding **one regional density comparison**. Pass 2 ranked well (AUROC 0.9353), but a sharp pneumonia film can still score as normal. Example 03 suggests a complementary clue: the lung behind the ribs is relatively bright. The pass-1 diagnostics support testing *where* that brightness occurs: channel 4 had a lower whole-image mean on pneumonia, but a higher contribution from the lung-weighted cells. I would not treat higher absolute brightness as evidence of pneumonia.

The new cue is **mid-chest density minus reference density**. I use channels 4 minus 5, which measure the local intensity floor above 0.32 with the response capped at 0.30. The cap keeps very bright bone or hardware from casting an arbitrarily large vote. The chest mask uses rows 1 and 2, favors the inner columns, and discounts the lower image-right inner cell because it includes the heart. The reference uses the two inner cells in each of rows 0 and 3, toward the neck and upper abdomen. I avoid the corner cells as references since they often contain air. This comparison can still be affected by cropping; it is a hypothesis to test, not an exposure correction guaranteed to work across hospitals.

All conv1 and conv2 filters are unchanged. The existing whole-field negative votes from channels 6, 12, 13, 22 and 23 are unchanged. The new cue has a gain of 8: a chest-to-reference difference of one eighth of the input intensity scale adds one logit. Both masks sum to one, so equal capped density in chest and reference adds zero. I leave the bias at **+3.5**. My prediction is **practice AUROC around 0.95**; since this is a new batch, a small difference by itself won't establish improvement.

```python
# weights_diag_v3.py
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
        lines, ridges = [], []
        for i, d in enumerate((y-x, y+x, y, x)):
            line = unit(d == 0)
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
        cross = y if i == 2 else x
        taper = 3 - np.abs(cross)
        k = unit((d > 0) * taper) - unit((d < 0) * taper)
        w[i, 0], w[i+1, 0] = k, -k

    _, ridges5 = ridge_bank(2)
    for j, k in enumerate(ridges5):
        w[6+j, 0] = k

    rad = np.maximum(np.abs(x), np.abs(y))
    spot = unit(g * (rad <= 1)) - unit(rad == 2)
    fine = np.asarray((x == 0) & (y == 0), np.float32)
    fine -= unit(np.abs(x) + np.abs(y) == 1)
    w[10, 0], w[11, 0] = spot, -spot
    w[12, 0], w[13, 0] = fine, -fine
    w[14, 0], w[15, 0] = g, g
    b[14], b[15] = -0.28, -0.52

    v[0, 0] = s
    v[1, 1] = -s
    a[1] = 1.0
    for out, hinge, center, width in (
        (2, 14, 0.28, 0.19), (3, 15, 0.52, 0.23)
    ):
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
    v[16, 0], v[17, 0] = dog, -dog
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
    v[27, 1] = -1.8*s
    v[27, 0] = -0.8*s
    v[27, 2:6] = -0.22*s
    a[27] = 1.8 - 0.36
    for out, d in ((28, cx), (30, cy)):
        k = unit(d == 1) - unit(d == -1)
        v[out, 0], v[out+1, 0] = k, -k

    field = np.full((4, 4), 1.0/16.0, dtype=np.float32)
    for out, strength in ((12, -24), (13, -24), (6, -16),
                          (22, -4), (23, -4)):
        f[out] = strength * field

    chest = unit([[0, 0, 0, 0],
                  [.06, .23, .21, .06],
                  [.08, .16, .12, .08],
                  [0, 0, 0, 0]])
    reference = unit([[0, 1, 1, 0],
                      [0, 0, 0, 0],
                      [0, 0, 0, 0],
                      [0, 1, 1, 0]])
    f[4] = 8.0 * (chest - reference)
    f[5] = -f[4]

    return {
        "conv1.weight": w,
        "conv1.bias": b,
        "conv2.weight": v,
        "conv2.bias": a,
        "fc.weight": f.reshape(1, 512),
        "fc.bias": np.array([3.5], dtype=np.float32),
    }
```

## USER

OK: api_runs/F_r2/pass_03.py -> 5,569 parameters, all shapes correct, all finite.
  conv1.weight   (16, 1, 5, 5)    min -1.0000  max +1.0000  mean +0.0050
  conv1.bias     (16,)            min -0.5200  max +1.0000  mean +0.0125
  conv2.weight   (32, 16, 3, 3)   min -1.0000  max +1.0000  mean +0.0023
  conv2.bias     (32,)            min -1.0000  max +1.4400  mean +0.0662
  fc.weight      (1, 512)         min -2.0000  max +2.0000  mean -0.1406
  fc.bias        (1,)             min +3.5000  max +3.5000  mean +3.5000
PRACTICE PASS 3/20  (n=256 practice images; label 1 = PNEUMONIA)
AUROC 0.9327 | accuracy 0.8438 | sensitivity 0.9451 | specificity 0.5946
mean P(pneumonia): pneumonia images 0.8066, normal images 0.4307
practice_image_id,label,p_pneumonia
P01903,0,0.0576
P01685,0,0.1175
P01303,0,0.1005
P00718,0,0.4047
P04427,1,0.8175
P02816,1,0.8686
P03855,1,0.9390
P04071,1,0.7550
P05166,1,0.9154
P03272,1,0.8645
P04488,1,0.9414
P01236,0,0.6176
P03393,1,0.9769
P01170,0,0.2522
P05056,1,0.9025
P05224,1,0.8479
P03318,1,0.9413
P04446,1,0.7633
P04444,1,0.8002
P05380,1,0.9299
P02781,1,0.9609
P03016,1,0.9109
P01059,0,0.3490
P04123,1,0.5162
P04091,1,0.7407
P02914,1,0.9521
P02079,1,0.7077
P05525,1,0.8602
P01550,0,0.5810
P02550,1,0.6903
P00768,0,0.2853
P01373,0,0.6893
P04090,1,0.6659
P04910,1,0.7508
P05725,1,0.4817
P01769,0,0.1233
P01692,0,0.2299
P02955,1,0.7318
P03086,1,0.9000
P04502,1,0.9574
P05167,1,0.4612
P05107,1,0.9135
P05804,1,0.9228
P01867,0,0.7198
P01498,0,0.1907
P03631,1,0.9283
P05032,1,0.6883
P02358,1,0.8919
P05225,1,0.9167
P02551,1,0.8223
P05580,1,0.9335
P05058,1,0.8094
P02164,1,0.7187
P00789,0,0.2630
P01198,0,0.7227
P00854,0,0.4917
P02915,1,0.8289
P01021,0,0.2335
P05641,1,0.7800
P01962,1,0.7305
P03373,1,0.9450
P04491,1,0.9126
P03222,1,0.6954
P02558,1,0.5602
P01111,0,0.7434
P03199,1,0.9248
P04340,1,0.7439
P04482,1,0.8081
P04310,1,0.6185
P05120,1,0.9345
P05027,1,0.8515
P05653,1,0.3704
P02068,1,0.8256
P04292,1,0.9389
P04988,1,0.9252
P03351,1,0.8418
P01508,0,0.4318
P02037,1,0.9032
P05252,1,0.9179
P05031,1,0.4356
P05159,1,0.5358
P05421,1,0.9376
P02178,1,0.6746
P01046,0,0.4413
P00749,0,0.2774
P03117,1,0.7351
P02067,1,0.6426
P01461,0,0.4694
P02972,1,0.9270
P01334,0,0.5731
P01689,0,0.2487
P01998,1,0.9066
P03454,1,0.8976
P04426,1,0.1503
P02476,1,0.7504
P05060,1,0.7941
P04500,1,0.9060
P04869,1,0.6992
P04208,1,0.8794
P02548,1,0.5851
P03780,1,0.7219
P02796,1,0.7499
P01399,0,0.4083
P04089,1,0.7720
P02131,1,0.4619
P04504,1,0.9240
P03542,1,0.8435
P01382,0,0.3632
P03727,1,0.8450
P00751,0,0.6466
P01326,0,0.3163
P01566,0,0.5763
P01603,0,0.0735
P04232,1,0.8998
P04837,1,0.8730
P03670,1,0.8720
P04603,1,0.6550
P01512,0,0.3156
P02365,1,0.5326
P02782,1,0.7091
P05270,1,0.8879
P02271,1,0.9138
P03635,1,0.8182
P03305,1,0.8982
P04623,1,0.8437
P00734,0,0.4698
P02798,1,0.7305
P02557,1,0.9102
P02398,1,0.7952
P02101,1,0.9382
P01238,0,0.1382
P04124,1,0.9061
P04946,1,0.7758
P02508,1,0.9423
P02540,1,0.9374
P04498,1,0.8351
P05537,1,0.8126
P03534,1,0.8363
P01817,0,0.3783
P03048,1,0.7503
P05823,1,0.8383
P05739,1,0.9339
P02477,1,0.6759
P05555,1,0.7814
P01804,0,0.3557
P00776,0,0.6181
P01141,0,0.5509
P02631,1,0.7697
P00684,0,0.2641
P00853,0,0.6346
P01176,0,0.2714
P00798,0,0.6528
P01005,0,0.5031
P00840,0,0.5037
P03315,1,0.9600
P04436,1,0.9387
P02027,1,0.9244
P01564,0,0.7879
P04503,1,0.9662
P01402,0,0.4930
P04450,1,0.8917
P01254,0,0.6186
P03087,1,0.8344
P01467,0,0.7642
P00748,0,0.2786
P05165,1,0.6860
P04429,1,0.7731
P03047,1,0.6951
P04119,1,0.7984
P03120,1,0.8474
P01971,1,0.9124
P03035,1,0.4195
P04428,1,0.8903
P04639,1,0.7633
P03129,1,0.8896
P02553,1,0.9166
P02360,1,0.9337
P04622,1,0.8324
P01941,0,0.8017
P01243,0,0.1096
P05673,1,0.8821
P05584,1,0.9211
P01698,0,0.7461
P04487,1,0.8016
P02620,1,0.8600
P04434,1,0.8113
P03069,1,0.3035
P02124,1,0.9087
P05055,1,0.7677
P01542,0,0.1889
P01800,0,0.5871
P01471,0,0.2394
P05615,1,0.8265
P00857,0,0.5093
P02783,1,0.9175
P01973,1,0.8824
P01171,0,0.3343
P04937,1,0.9445
P04439,1,0.7199
P04777,1,0.9383
P03243,1,0.4575
P01218,0,0.2383
P01150,0,0.6132
P03374,1,0.9264
P01390,0,0.2542
P02552,1,0.9441
P00977,0,0.7883
P02779,1,0.8357
P02361,1,0.6492
P05590,1,0.9422
P03516,1,0.9146
P00852,0,0.5488
P04833,1,0.8030
P03180,1,0.8355
P02897,1,0.4769
P02455,1,0.8703
P03892,1,0.6705
P04388,1,0.8408
P00874,0,0.1955
P05558,1,0.8544
P01454,0,0.5453
P00761,0,0.6208
P01805,0,0.1433
P03668,1,0.6897
P04104,1,0.8617
P05129,1,0.8979
P01586,0,0.1299
P02208,1,0.6627
P05407,1,0.7527
P04336,1,0.7111
P04337,1,0.8294
P04950,1,0.7733
P05244,1,0.9153
P02391,1,0.9429
P02549,1,0.6555
P03353,1,0.8140
P01558,0,0.7312
P05054,1,0.8505
P01773,0,0.4720
P01257,0,0.3850
P03633,1,0.7992
P03383,1,0.9594
P05368,1,0.9106
P01379,0,0.6349
P01110,0,0.3711
P04289,1,0.6239
P05155,1,0.9157
P05776,1,0.8320
P01743,0,0.3978
P01190,0,0.6878
P04389,1,0.9130
P03861,1,0.9633
P05338,1,0.6154
P02740,1,0.9210
P03241,1,0.9460
P04605,1,0.6675

CHANNEL DIAGNOSTICS (same practice images; label 1 = PNEUMONIA)
separation = AUROC of that channel's mean activation alone (0.5 = no separation; above 0.5 = higher on pneumonia, below 0.5 = higher on normal). silent = share of images where the channel is 0 everywhere.
conv1 (after ReLU + max-pool, mean over the whole 56x56 map):
channel,mean_normal,mean_pneumonia,separation,silent
conv1.0,0.4178,0.3340,0.204,0.00
conv1.1,0.6349,0.7028,0.765,0.00
conv1.2,0.0317,0.0212,0.100,0.00
conv1.3,0.0313,0.0205,0.089,0.00
conv1.4,0.0383,0.0276,0.093,0.00
conv1.5,0.0387,0.0284,0.104,0.00
conv1.6,0.0153,0.0099,0.097,0.00
conv1.7,0.0150,0.0097,0.093,0.00
conv1.8,0.0239,0.0172,0.079,0.00
conv1.9,0.0162,0.0115,0.160,0.00
conv1.10,0.0190,0.0136,0.097,0.00
conv1.11,0.0184,0.0131,0.089,0.00
conv1.12,0.0143,0.0103,0.116,0.00
conv1.13,0.0139,0.0096,0.101,0.00
conv1.14,0.2131,0.1646,0.251,0.00
conv1.15,0.0756,0.0549,0.309,0.00
conv2 (after ReLU + max-pool + 4x4 average, mean over the 16 cells); logit_* = this channel's mean contribution to the logit (its 16 fc weights x its 16 cell values) per class:
channel,mean_normal,mean_pneumonia,separation,silent,logit_normal,logit_pneumonia
conv2.0,0.4535,0.3602,0.190,0.00,+0.0000,+0.0000
conv2.1,0.4304,0.3554,0.221,0.00,+0.0000,+0.0000
conv2.2,0.0244,0.0228,0.408,0.00,+0.0000,+0.0000
conv2.3,0.0734,0.0597,0.219,0.00,+0.0000,+0.0000
conv2.4,0.1661,0.1310,0.304,0.00,-0.0672,+0.9950
conv2.5,0.0262,0.0191,0.379,0.01,+0.1763,-0.1135
conv2.6,0.0651,0.0462,0.078,0.00,-1.0418,-0.7396
conv2.7,0.2134,0.1771,0.164,0.00,+0.0000,+0.0000
conv2.8,0.0198,0.0129,0.095,0.00,+0.0000,+0.0000
conv2.9,0.0194,0.0127,0.093,0.00,+0.0000,+0.0000
conv2.10,0.0322,0.0239,0.089,0.00,+0.0000,+0.0000
conv2.11,0.0216,0.0150,0.138,0.00,+0.0000,+0.0000
conv2.12,0.0468,0.0313,0.082,0.00,-1.1224,-0.7507
conv2.13,0.0459,0.0310,0.084,0.00,-1.1024,-0.7437
conv2.14,0.0573,0.0432,0.090,0.00,+0.0000,+0.0000
conv2.15,0.0365,0.0267,0.168,0.00,+0.0000,+0.0000
conv2.16,0.0389,0.0290,0.100,0.00,+0.0000,+0.0000
conv2.17,0.0374,0.0276,0.108,0.00,+0.0000,+0.0000
conv2.18,0.0247,0.0178,0.092,0.00,+0.0000,+0.0000
conv2.19,0.0239,0.0172,0.094,0.00,+0.0000,+0.0000
conv2.20,0.0184,0.0133,0.114,0.00,+0.0000,+0.0000
conv2.21,0.0175,0.0124,0.105,0.00,+0.0000,+0.0000
conv2.22,0.0774,0.0508,0.088,0.00,-0.3094,-0.2031
conv2.23,0.0974,0.0725,0.098,0.00,-0.3897,-0.2898
conv2.24,0.0173,0.0139,0.180,0.00,+0.0000,+0.0000
conv2.25,0.0250,0.0181,0.121,0.00,+0.0000,+0.0000
conv2.26,0.0240,0.0164,0.085,0.00,+0.0000,+0.0000
conv2.27,0.1150,0.1007,0.396,0.00,+0.0000,+0.0000
conv2.28,0.0578,0.0389,0.094,0.00,+0.0000,+0.0000
conv2.29,0.0581,0.0391,0.090,0.00,+0.0000,+0.0000
conv2.30,0.0664,0.0506,0.114,0.00,+0.0000,+0.0000
conv2.31,0.0659,0.0514,0.155,0.00,+0.0000,+0.0000
fc.bias +3.5000

## ASTRA (turn 3)

PRACTICE PASS 4

The pass-3 density comparison voted in the intended direction on average, but specificity fell to 0.595 and AUROC was essentially unchanged on a different batch. One weakness is visible in the examples: the top and bottom reference cells contain varying amounts of black padding. A dark reference raises the pneumonia score **even if the lung pixels haven't changed**. Lowering the bias would not fix that ranking error.

I’m testing one revision: **give missing reference tissue a neutral density instead of zero**. Channel 7 already measures smoothed intensity clipped at 0.28. Dividing it by 0.28 gives a soft support signal: zero on black, one on sufficiently bright tissue, and intermediate on dark anatomy. In reference cells only, I fill the unsupported fraction with 0.15, the midpoint of the capped density range \([0,0.30]\). Thus a fully supported reference gives exactly the pass-3 score; a wholly black reference loses its artificial advantage. This is an approximation because channel 7 cannot perfectly distinguish padding from dark tissue.

All convolutional filters, the chest mask, and the whole-field texture votes are unchanged. The new positive FC weights on channel 7 and the matching negative bias offset implement the fill together; the bias change is **not** fitted to the observed probabilities. I expect **AUROC around 0.94**. I’ll look for specificity to recover without giving up the ranking benefit of the texture cues.

```python
# weights_diag_v4.py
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
        lines, ridges = [], []
        for i, d in enumerate((y-x, y+x, y, x)):
            line = unit(d == 0)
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
        cross = y if i == 2 else x
        taper = 3 - np.abs(cross)
        k = unit((d > 0) * taper) - unit((d < 0) * taper)
        w[i, 0], w[i+1, 0] = k, -k

    _, ridges5 = ridge_bank(2)
    for j, k in enumerate(ridges5):
        w[6+j, 0] = k

    rad = np.maximum(np.abs(x), np.abs(y))
    spot = unit(g * (rad <= 1)) - unit(rad == 2)
    fine = np.asarray((x == 0) & (y == 0), dtype=np.float32)
    fine -= unit(np.abs(x) + np.abs(y) == 1)
    w[10, 0], w[11, 0] = spot, -spot
    w[12, 0], w[13, 0] = fine, -fine
    w[14, 0], w[15, 0] = g, g
    b[14], b[15] = -0.28, -0.52

    v[0, 0] = s
    v[1, 1] = -s
    a[1] = 1.0
    for out, hinge, center, width in (
        (2, 14, 0.28, 0.19), (3, 15, 0.52, 0.23)
    ):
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
    center3 = np.asarray((cx == 0) & (cy == 0), dtype=np.float32)
    dog = center3 - unit((cx != 0) | (cy != 0))
    v[16, 0], v[17, 0] = dog, -dog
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
    v[27, 1] = -1.8*s
    v[27, 0] = -0.8*s
    v[27, 2:6] = -0.22*s
    a[27] = 1.8 - 0.36
    for out, d in ((28, cx), (30, cy)):
        k = unit(d == 1) - unit(d == -1)
        v[out, 0], v[out+1, 0] = k, -k

    field = np.full((4, 4), 1.0/16.0, dtype=np.float32)
    for out, strength in ((12, -24), (13, -24), (6, -16),
                          (22, -4), (23, -4)):
        f[out] = strength * field

    chest = unit([[0, 0, 0, 0],
                  [.06, .23, .21, .06],
                  [.08, .16, .12, .08],
                  [0, 0, 0, 0]])
    reference = unit([[0, 1, 1, 0],
                      [0, 0, 0, 0],
                      [0, 0, 0, 0],
                      [0, 1, 1, 0]])

    density_gain = 8.0
    fill = 0.15
    support_cap = 0.28
    f[4] = density_gain * (chest - reference)
    f[5] = -f[4]

    # Subtract gain * reference_mean(fill * (1 - support)).
    f[7] = (density_gain * fill / support_cap) * reference
    bias = 3.5 - density_gain * fill

    return {
        "conv1.weight": w,
        "conv1.bias": b,
        "conv2.weight": v,
        "conv2.bias": a,
        "fc.weight": f.reshape(1, 512),
        "fc.bias": np.array([bias], dtype=np.float32),
    }
```

## USER

OK: api_runs/F_r2/pass_04.py -> 5,569 parameters, all shapes correct, all finite.
  conv1.weight   (16, 1, 5, 5)    min -1.0000  max +1.0000  mean +0.0050
  conv1.bias     (16,)            min -0.5200  max +1.0000  mean +0.0125
  conv2.weight   (32, 16, 3, 3)   min -1.0000  max +1.0000  mean +0.0023
  conv2.bias     (32,)            min -1.0000  max +1.4400  mean +0.0662
  fc.weight      (1, 512)         min -2.0000  max +2.0000  mean -0.1323
  fc.bias        (1,)             min +2.3000  max +2.3000  mean +2.3000
PRACTICE PASS 4/20  (n=256 practice images; label 1 = PNEUMONIA)
AUROC 0.9472 | accuracy 0.8594 | sensitivity 0.8639 | specificity 0.8462
mean P(pneumonia): pneumonia images 0.6904, normal images 0.3192
practice_image_id,label,p_pneumonia
P03783,1,0.6703
P01107,0,0.3804
P04604,1,0.6827
P05699,1,0.4829
P02496,1,0.4357
P05502,1,0.8875
P00678,0,0.3580
P03021,1,0.4213
P05357,1,0.7875
P05746,1,0.8462
P01914,0,0.5320
P04908,1,0.6288
P04433,1,0.8452
P05168,1,0.8783
P03118,1,0.2978
P03891,1,0.5034
P02974,1,0.4780
P00698,0,0.5794
P01548,0,0.6494
P03352,1,0.7626
P05696,1,0.6589
P02353,1,0.3672
P01763,0,0.3536
P02163,1,0.8286
P00775,0,0.3282
P02179,1,0.6853
P05811,0,0.5626
P04437,1,0.7048
P01654,0,0.1721
P02053,1,0.7235
P03514,1,0.5481
P03434,1,0.8767
P01287,0,0.3229
P03126,1,0.4014
P01915,0,0.3936
P05775,1,0.6015
P05570,1,0.7696
P05057,1,0.7658
P00760,0,0.2956
P04940,1,0.8419
P04256,1,0.6255
P04906,1,0.5462
P03664,1,0.6933
P04954,1,0.5104
P04078,1,0.9156
P05269,1,0.7152
P00952,0,0.0789
P05809,0,0.5364
P04939,1,0.6422
P04495,1,0.8032
P05821,1,0.8697
P01172,0,0.2028
P03015,1,0.7091
P00821,0,0.3214
P01401,0,0.3441
P03024,1,0.7061
P05105,1,0.6300
P01118,0,0.3274
P03846,1,0.6822
P00665,0,0.2385
P05240,1,0.8903
P02183,1,0.8139
P03027,1,0.8045
P01570,0,0.4064
P02533,1,0.3521
P04609,1,0.8213
P04970,1,0.6934
P03860,1,0.4431
P04499,1,0.7609
P03304,1,0.7270
P02531,1,0.3021
P04468,1,0.6542
P02397,1,0.7276
P01128,0,0.3329
P00628,0,0.1101
P02682,1,0.7021
P03858,1,0.7081
P03894,1,0.7053
P05130,1,0.7662
P02273,1,0.6552
P03242,1,0.6426
P04835,1,0.7739
P04814,1,0.7857
P04432,1,0.6709
P03028,1,0.7409
P05226,1,0.8913
P05127,1,0.6205
P04079,1,0.8822
P04955,1,0.4425
P02180,1,0.3522
P04501,1,0.7273
P02504,1,0.7706
P02300,1,0.7360
P04836,1,0.2195
P02743,1,0.6971
P03244,1,0.5073
P04126,1,0.6564
P04443,1,0.7787
P05516,1,0.7759
P03025,1,0.6531
P01360,0,0.1448
P03317,1,0.7616
P02339,1,0.8204
P02973,1,0.7590
P04947,1,0.6783
P00729,0,0.2837
P01931,0,0.3211
P03355,1,0.8228
P04447,1,0.7650
P02554,1,0.9150
P04451,1,0.5592
P03036,1,0.4417
P00862,0,0.1189
P02408,1,0.6838
P05672,1,0.9280
P05738,1,0.8120
P05369,1,0.8725
P03319,1,0.8780
P00816,0,0.3843
P01533,0,0.3695
P01735,0,0.2917
P03639,1,0.7363
P05586,1,0.8480
P00679,0,0.3102
P04490,1,0.7846
P01047,0,0.6229
P02052,1,0.4992
P03026,1,0.5926
P02191,1,0.9013
P05208,1,0.8861
P02797,1,0.5508
P03782,1,0.7522
P00638,0,0.2526
P05808,0,0.6657
P04904,1,0.5946
P02152,1,0.8527
P01972,1,0.6987
P03839,1,0.7240
P03632,1,0.8713
P04483,1,0.6333
P02362,1,0.5357
P02368,1,0.8406
P05807,1,0.7597
P03072,1,0.5266
P03181,1,0.5730
P02272,1,0.8540
P05358,1,0.8363
P01963,1,0.8310
P02207,1,0.6332
P04467,1,0.4403
P02911,1,0.8856
P01109,0,0.2622
P00861,0,0.2227
P03354,1,0.5782
P02033,1,0.4423
P01381,0,0.0548
P00802,0,0.2088
P03294,1,0.7615
P00858,0,0.2400
P04936,1,0.8885
P02777,1,0.6846
P02555,1,0.8537
P02185,1,0.6271
P02080,1,0.7107
P01678,0,0.3629
P01119,0,0.1775
P01032,0,0.4248
P04867,1,0.6908
P00866,0,0.5247
P03929,1,0.7010
P04602,1,0.5866
P03392,1,0.5900
P04128,1,0.6365
P04438,1,0.8038
P05806,1,0.8452
P03269,1,0.6594
P05654,1,0.8674
P05161,1,0.5904
P01388,0,0.1983
P00687,0,0.3195
P01658,0,0.2966
P04907,1,0.8412
P02383,1,0.6803
P02630,1,0.4982
P02752,1,0.8334
P03017,1,0.8473
P01252,0,0.2799
P04309,1,0.4183
P04909,1,0.7853
P01801,0,0.2865
P05408,1,0.8890
P05318,1,0.5379
P03263,1,0.6272
P04260,1,0.6535
P02912,1,0.8657
P04638,1,0.3419
P04158,1,0.7021
P00728,0,0.1709
P04989,1,0.6719
P04449,1,0.6478
P04258,1,0.5347
P03014,1,0.8636
P02681,1,0.7875
P05422,1,0.7327
P02359,1,0.8359
P01707,0,0.3660
P01856,0,0.1107
P05773,1,0.9151
P01978,1,0.8455
P00855,0,0.5118
P04621,1,0.8038
P01023,0,0.1299
P01126,0,0.3307
P03013,1,0.8119
P03533,1,0.7648
P04969,1,0.5189
P01513,0,0.3202
P01950,0,0.6140
P05442,1,0.2710
P05026,1,0.8227
P01444,0,0.1711
P02184,1,0.7436
P03182,1,0.8462
P05375,1,0.7157
P01543,0,0.4807
P02503,1,0.3681
P00746,0,0.4520
P04905,1,0.6192
P04496,1,0.4734
P00797,0,0.2232
P04068,1,0.7504
P01662,0,0.1501
P02776,1,0.6940
P01122,0,0.3837
P03122,1,0.8262
P02392,1,0.3360
P05745,1,0.7172
P01314,0,0.0858
P02270,1,0.6451
P03349,1,0.6474
P01274,0,0.2126
P03034,1,0.8938
P02454,1,0.4112
P01235,0,0.4023
P05460,1,0.5429
P05121,1,0.8425
P04431,1,0.4700
P05569,1,0.6981
P02954,1,0.7500
P03116,1,0.7427
P05794,1,0.7805
P02396,1,0.7096
P02034,1,0.6578
P02763,1,0.7581
P01686,0,0.1798
P04081,1,0.7424

CHANNEL DIAGNOSTICS (same practice images; label 1 = PNEUMONIA)
separation = AUROC of that channel's mean activation alone (0.5 = no separation; above 0.5 = higher on pneumonia, below 0.5 = higher on normal). silent = share of images where the channel is 0 everywhere.
conv1 (after ReLU + max-pool, mean over the whole 56x56 map):
channel,mean_normal,mean_pneumonia,separation,silent
conv1.0,0.4292,0.3391,0.193,0.00
conv1.1,0.6245,0.6981,0.775,0.00
conv1.2,0.0323,0.0218,0.084,0.00
conv1.3,0.0318,0.0207,0.069,0.00
conv1.4,0.0391,0.0276,0.071,0.00
conv1.5,0.0401,0.0283,0.074,0.00
conv1.6,0.0157,0.0100,0.069,0.00
conv1.7,0.0155,0.0099,0.069,0.00
conv1.8,0.0242,0.0172,0.074,0.00
conv1.9,0.0166,0.0119,0.147,0.00
conv1.10,0.0194,0.0138,0.085,0.00
conv1.11,0.0191,0.0131,0.070,0.00
conv1.12,0.0147,0.0104,0.092,0.00
conv1.13,0.0143,0.0098,0.083,0.00
conv1.14,0.2199,0.1676,0.241,0.00
conv1.15,0.0788,0.0565,0.283,0.00
conv2 (after ReLU + max-pool + 4x4 average, mean over the 16 cells); logit_* = this channel's mean contribution to the logit (its 16 fc weights x its 16 cell values) per class:
channel,mean_normal,mean_pneumonia,separation,silent,logit_normal,logit_pneumonia
conv2.0,0.4663,0.3656,0.176,0.00,+0.0000,+0.0000
conv2.1,0.4420,0.3600,0.207,0.00,+0.0000,+0.0000
conv2.2,0.0247,0.0230,0.399,0.00,+0.0000,+0.0000
conv2.3,0.0740,0.0600,0.211,0.00,+0.0000,+0.0000
conv2.4,0.1718,0.1339,0.287,0.00,-0.1489,+0.9961
conv2.5,0.0270,0.0201,0.345,0.01,+0.2176,-0.1196
conv2.6,0.0667,0.0467,0.065,0.00,-1.0671,-0.7472
conv2.7,0.2183,0.1793,0.148,0.00,+0.8449,+0.4825
conv2.8,0.0203,0.0130,0.070,0.00,+0.0000,+0.0000
conv2.9,0.0201,0.0128,0.069,0.00,+0.0000,+0.0000
conv2.10,0.0328,0.0238,0.081,0.00,+0.0000,+0.0000
conv2.11,0.0220,0.0154,0.127,0.00,+0.0000,+0.0000
conv2.12,0.0478,0.0318,0.059,0.00,-1.1463,-0.7622
conv2.13,0.0475,0.0315,0.057,0.00,-1.1394,-0.7557
conv2.14,0.0581,0.0430,0.085,0.00,+0.0000,+0.0000
conv2.15,0.0371,0.0277,0.162,0.00,+0.0000,+0.0000
conv2.16,0.0396,0.0292,0.088,0.00,+0.0000,+0.0000
conv2.17,0.0392,0.0277,0.078,0.00,+0.0000,+0.0000
conv2.18,0.0253,0.0181,0.079,0.00,+0.0000,+0.0000
conv2.19,0.0247,0.0173,0.070,0.00,+0.0000,+0.0000
conv2.20,0.0189,0.0134,0.090,0.00,+0.0000,+0.0000
conv2.21,0.0181,0.0126,0.085,0.00,+0.0000,+0.0000
conv2.22,0.0788,0.0516,0.070,0.00,-0.3152,-0.2064
conv2.23,0.1002,0.0723,0.072,0.00,-0.4008,-0.2892
conv2.24,0.0174,0.0141,0.181,0.00,+0.0000,+0.0000
conv2.25,0.0259,0.0183,0.097,0.00,+0.0000,+0.0000
conv2.26,0.0246,0.0165,0.072,0.00,+0.0000,+0.0000
conv2.27,0.1184,0.1030,0.375,0.00,+0.0000,+0.0000
conv2.28,0.0592,0.0402,0.083,0.00,+0.0000,+0.0000
conv2.29,0.0594,0.0401,0.073,0.00,+0.0000,+0.0000
conv2.30,0.0671,0.0509,0.125,0.00,+0.0000,+0.0000
conv2.31,0.0677,0.0521,0.164,0.00,+0.0000,+0.0000
fc.bias +2.3000