"""Known issue M4-3: one SD read that blocks longer than the ring buffer stops the axes dead.

Run in harness/ after building ./h. This reports the behaviour; it does not fail on it yet.
"""
import subprocess

FILE = "../samples/m3_airprint/M3_4FL.ist"
for ms in (300, 350, 400):
    worst = 0.0
    for nth in range(20, 60, 3):
        out = subprocess.run(["./h", FILE, "P=1", f"D={nth}", f"S={ms}"], capture_output=True, text=True).stdout
        ax = [[], []]
        for line in open("all.txt"):
            a, t, _ = line.split()
            if a in "01" and float(t) < 1e7:
                ax[int(a)].append(float(t))
        ts = sorted(ax[0] + ax[1])
        for t, nxt in zip(ts, ts[1:]):
            if nxt - t > 15000:
                for steps in ax:  # speed over the last 3 ms before a gap longer than 15 ms
                    worst = max(worst, sum(t - 3000 < x <= t for x in steps) * 0.01 / 0.003)
    print(f"SD read blocked {ms} ms: fastest dead stop {worst:.0f} mm/s, last result: {out.strip().splitlines()[-1][:6]}")
