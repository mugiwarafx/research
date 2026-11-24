"""Optional: how long is one RoboDK API round trip compared with a control tick?

Needs the RoboDK application already running on this machine and the `robodk` Python package.
By default it only reads: it asks RoboDK for the simulation speed N times and reports the round trip.
With --set-speed it also times robot.setSpeed() on the first robot of the open station, which
changes that robot's speed setting (off by default; the previous behaviour is not restored).

It was not run for this study.
"""
from __future__ import annotations

import argparse
import json
import os
import socket
import statistics
import time


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--calls", type=int, default=300)
    ap.add_argument("--port", type=int, default=20500, help="RoboDK API port")
    ap.add_argument("--set-speed", type=float, default=None, help="also time robot.setSpeed(<mm/s>)")
    ap.add_argument("--out", default="results/robodk_probe.json")
    args = ap.parse_args()
    result = {"calls": args.calls}
    try:
        with socket.create_connection(("localhost", args.port), timeout=1.0):
            pass
    except OSError as ex:
        result["status"] = f"RoboDK is not listening on localhost:{args.port} ({ex}); start RoboDK and rerun"
    else:
        try:
            from robodk.robolink import ITEM_TYPE_ROBOT, Robolink

            rdk = Robolink(port=args.port)
            try:
                result["robodk_version"] = str(rdk.Version())
            except Exception as ex:                      # noqa: BLE001 - optional information only
                result["robodk_version"] = f"unavailable ({ex})"
            for _ in range(20):
                rdk.SimulationSpeed()
            samples = []
            for _ in range(args.calls):
                t0 = time.perf_counter()
                rdk.SimulationSpeed()
                samples.append(time.perf_counter() - t0)
            samples.sort()
            result.update(status="ok", read_round_trip_us_median=1e6 * statistics.median(samples),
                          read_round_trip_us_p90=1e6 * samples[int(0.9 * len(samples))])
            if args.set_speed is not None:
                robot = rdk.Item("", ITEM_TYPE_ROBOT)
                if robot.Valid():
                    samples = []
                    for _ in range(args.calls):
                        t0 = time.perf_counter()
                        robot.setSpeed(args.set_speed)
                        samples.append(time.perf_counter() - t0)
                    samples.sort()
                    result.update(robot=robot.Name(), set_speed_us_median=1e6 * statistics.median(samples),
                                  set_speed_us_p90=1e6 * samples[int(0.9 * len(samples))])
                else:
                    result["set_speed"] = "no robot in the open station"
        except Exception as ex:                          # noqa: BLE001 - report instead of failing the night
            result["status"] = f"failed: {type(ex).__name__}: {ex}"
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w") as fh:
        json.dump(result, fh, indent=1)
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
