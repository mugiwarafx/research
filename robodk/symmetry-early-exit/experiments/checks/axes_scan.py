"""Check 1: certified axes of every output term of the W1 corpus, the example controllers of pyfuzzylite.

Reads the controller definitions shipped with pyfuzzylite and the certificate of the experiment
package (flcommon.axis_of), unchanged.  No timing, no random inputs.  Run from the folder that holds `experiments/`:

    experiments/reference/.venv/bin/python -B experiments/checks/axes_scan.py > experiments/checks/axes_scan.txt
"""
import collections
import glob
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "reference"))

import fuzzylite as fl  # noqa: E402

from flcommon import EXAMPLES, REL_TOL, axis_of  # noqa: E402

outputs = same_axis_groups = 0
for path in sorted(glob.glob(os.path.join(EXAMPLES, "**", "*.fll"), recursive=True)):
    engine = fl.FllImporter().from_file(path)
    for ov in engine.output_variables:
        if type(ov.defuzzifier).__name__ != "Centroid":
            continue
        outputs += 1
        lo, hi = ov.minimum, ov.maximum
        tol = REL_TOL * (hi - lo)
        named = collections.Counter()
        for rb in engine.rule_blocks:
            for rule in rb.rules:
                for prop in rule.consequent.conclusions:
                    if prop.variable is ov:
                        named[prop.term.name] += 1
        rb = engine.rule_blocks[0]
        print(f"\n{os.path.relpath(path, EXAMPLES)} :: {ov.name}  range [{lo:g}, {hi:g}]  "
              f"resolution {ov.defuzzifier.resolution}  implication {type(rb.implication).__name__}  "
              f"aggregation {type(ov.aggregation).__name__}")
        axes = []
        for t in ov.terms:
            ax = axis_of(t, lo, hi)
            axes.append((t.name, ax))
            print(f"    {t.name:28s} {type(t).__name__:12s} {t.parameters():44s} "
                  f"axis {'-' if ax is None else format(ax, 'g'):>8s}  rules naming it: {named[t.name]}")
        certified = [(n, a) for n, a in axes if a is not None]
        groups = []
        for n, a in certified:
            for g in groups:
                if abs(g[0][1] - a) <= tol:
                    g.append((n, a))
                    break
            else:
                groups.append([(n, a)])
        shared = [g for g in groups if len(g) > 1]
        same_axis_groups += len(shared)
        print(f"    certified {len(certified)} of {len(axes)}; groups of distinct terms sharing an axis: "
              f"{[[n for n, _ in g] for g in shared] or 'none'}")
print(f"\ncentroid outputs: {outputs}; outputs' groups of two or more certified terms on one axis: {same_axis_groups}")
