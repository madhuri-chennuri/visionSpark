"""Exercises 4 and 6: 2-D vectors, cosine vs Euclidean, and an SVG sketch. All numbers are computed."""
import os

from searchlab.maths import cosine, euclidean

ROOT = os.path.dirname(os.path.abspath(__file__))
Q = (4, 4)
CANDIDATES = {"A": (1, 1), "B": (4, 1), "C": (1, 5)}


def exercise_vectors():
    lines = ["EXERCISE (vector spaces): query Q = %s, candidates %s" % (Q, CANDIDATES),
             f"{'point':6s}{'vector':10s}{'cosine(Q,.)':14s}{'euclid(Q,.)':12s}"]
    for name, v in CANDIDATES.items():
        lines.append(f"{name:6s}{str(v):10s}{cosine(Q, v):<14.4f}{euclidean(Q, v):<12.4f}")
    best_cos = max(CANDIDATES, key=lambda n: cosine(Q, CANDIDATES[n]))
    best_euc = min(CANDIDATES, key=lambda n: euclidean(Q, CANDIDATES[n]))
    lines += [f"Closest by cosine similarity (highest): {best_cos}",
              f"Closest by Euclidean distance (lowest): {best_euc}",
              "A points in exactly the same direction as Q (angle 0) but is short, so it is FAR in Euclidean terms.",
              "B is nearer to Q in absolute position but points in a different direction, so cosine ranks it lower.",
              "Cosine compares direction (topic); Euclidean also compares magnitude (length)."]
    return lines, best_cos, best_euc


def exercise_cosine():
    pairs = [((1, 0), (1, 1)), ((1, 0), (0, 1)), ((1, 1), (0, 1))]
    lines = ["EXERCISE (cosine similarity): (1,0)·(1,1)=1, |(1,0)|=1, |(1,1)|=sqrt(2) -> 1/sqrt(2)",
             f"{'pair':22s}{'cosine':10s}{'euclid':10s}"]
    for a, b in pairs:
        lines.append(f"{str(a) + ' vs ' + str(b):22s}{cosine(a, b):<10.4f}{euclidean(a, b):<10.4f}")
    lines += ["(1,0) vs (1,1): 0.7071 -> 45 degrees apart, partly similar.",
              "(1,0) vs (0,1): 0.0000 -> 90 degrees apart (orthogonal), no similarity.",
              "So (1,1) is more similar to (1,0) than (0,1) is."]
    return lines


def write_svg(path):
    S, ox, oy, size = 70, 60, 440, 440      # scale px/unit, origin, canvas
    pt = lambda v: (ox + v[0] * S, oy - v[1] * S)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{size + 60}" height="{size + 40}" '
           f'font-family="sans-serif" font-size="13">',
           '<rect width="100%" height="100%" fill="white"/>',
           f'<line x1="{ox}" y1="{oy}" x2="{ox + 6 * S}" y2="{oy}" stroke="#444"/>',
           f'<line x1="{ox}" y1="{oy}" x2="{ox}" y2="{oy - 6 * S}" stroke="#444"/>']
    for i in range(1, 7):
        out.append(f'<text x="{ox + i * S - 4}" y="{oy + 16}">{i}</text>')
        out.append(f'<text x="{ox - 16}" y="{oy - i * S + 4}">{i}</text>')
    qx, qy = pt(Q)
    out.append(f'<line x1="{ox}" y1="{oy}" x2="{qx}" y2="{qy}" stroke="#d33" stroke-width="2"/>')
    out.append(f'<circle cx="{qx}" cy="{qy}" r="6" fill="#d33"/><text x="{qx + 9}" y="{qy - 6}" fill="#d33">Q {Q}</text>')
    for name, v in CANDIDATES.items():
        x, y = pt(v)
        out.append(f'<line x1="{ox}" y1="{oy}" x2="{x}" y2="{y}" stroke="#36c" stroke-dasharray="4 3"/>')
        out.append(f'<line x1="{qx}" y1="{qy}" x2="{x}" y2="{y}" stroke="#999" stroke-dasharray="2 3"/>')
        out.append(f'<circle cx="{x}" cy="{y}" r="6" fill="#36c"/>'
                   f'<text x="{x + 9}" y="{y + 16}" fill="#36c">{name} {v}  cos={cosine(Q, v):.3f}  d={euclidean(Q, v):.2f}</text>')
    out.append(f'<text x="10" y="20">Dashed blue: direction from origin. Grey: Euclidean distance to Q.</text>')
    out.append("</svg>")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(out))


if __name__ == "__main__":
    v_lines, _, _ = exercise_vectors()
    text = "\n".join(v_lines + [""] + exercise_cosine()) + "\n"
    print(text)
    os.makedirs(os.path.join(ROOT, "outputs"), exist_ok=True)
    with open(os.path.join(ROOT, "outputs", "math_exercises.txt"), "w", encoding="utf-8") as fh:
        fh.write(text)
    write_svg(os.path.join(ROOT, "outputs", "vector_sketch.svg"))
    print("wrote outputs/math_exercises.txt and outputs/vector_sketch.svg")
