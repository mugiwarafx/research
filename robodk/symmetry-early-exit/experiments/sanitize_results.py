"""Replaces machine-specific strings in the result files. No measurement is touched.

    python3 experiments/sanitize_results.py --check    reports what it would change and writes nothing
    python3 experiments/sanitize_results.py            rewrites the files under experiments/*/results/

In every text file under experiments/<experiment>/results/<machine>/ it replaces:

1. The host name that a run recorded (the "host" field of its JSON files), with the name of the
   machine's folder. A host name of the form ip-A-B-C-D is replaced in the same way.
2. The path of the working copy, with <ROOT>, and any other home directory, with <HOME>.
3. The names in the lists of the busiest other processes, with process-01, process-02 and so on. One
   name gets one number in every file. The CPU times next to the names are kept.
4. The identifier of a laptop battery.

Before it rewrites a file it stores the SHA-256 of that file in experiments/results-as-recorded.sha256,
which lists every result file as its run left it. Running it again changes nothing. Process names
that a later run finds are numbered after the ones already in use.
"""
import collections
import hashlib
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOP = HERE.parent
RECORD = HERE / "results-as-recorded.sha256"

# A folder name inside a path; a home directory followed by folders down to the working copy, whose
# folder name starts with "symexit"; and any other home directory.
SEGMENT = r"[^/\s\"'<>:;,()]+"
ROOT_PATH = re.compile(r"/(?:Users|home)/" + SEGMENT + r"(?:/" + SEGMENT + r")*?/symexit[\w.-]*")
HOME_PATH = re.compile(r"/(?:Users|home)/[\w.-]+")
EC2_HOST = re.compile(r"\bip-\d{1,3}-\d{1,3}-\d{1,3}-\d{1,3}\b")
HOST_FIELD = re.compile(r'"host":\s*"([^"]+)"')
# One entry of a list of other processes in a JSON file, and the same list written out in a summary.
PROCESS = re.compile(r'("name":\s*")([^"\\]+)(",\s*"cpu_seconds":\s*)([-+0-9.eE]+)')
BUSIEST = re.compile(r"(Busiest: )(.+?)(\.?)$", re.M)
BATTERY = re.compile(r"(InternalBattery-\d+ )\(id=\d+\)")
ALREADY = re.compile(r"process-\d+")


def result_files():
    """Every file under experiments/<experiment>/results/, in a fixed order."""
    files = []
    for results in sorted(HERE.glob("*/results")):
        for p in sorted(results.rglob("*")):
            # the load logs of a run list every other program of the machine: they are not in the repository
            if p.is_file() and "__pycache__" not in p.parts and not p.name.startswith("load"):
                files.append(p)
    return files


def machine_of(path):
    """The machine folder a result file belongs to: experiments/<experiment>/results/<machine>/..."""
    name = path.relative_to(HERE).parts[2]
    return name[:-len("-repeats")] if name.endswith("-repeats") else name


def read(path):
    """The text of a file, or None when it is not text."""
    try:
        with open(path, encoding="utf-8", newline="") as f:
            return f.read()
    except UnicodeDecodeError:
        return None


def learn(files):
    """Host names recorded by the runs, and the process names with their total CPU time."""
    hosts, processes, taken = {}, collections.Counter(), 0
    for p in files:
        text = read(p)
        if text is None:
            continue
        if p.suffix == ".json":
            for host in HOST_FIELD.findall(text):
                label = machine_of(p)
                if host != label:
                    assert hosts.get(host, label) == label, f"{host!r} is recorded on two machines"
                    hosts[host] = label
            for _, name, _, seconds in PROCESS.findall(text):
                if ALREADY.fullmatch(name):
                    taken = max(taken, int(name.split("-")[1]))
                else:
                    processes[name] += float(seconds)
    for host, label in list(hosts.items()):            # the short form of a name such as host.local
        short = host.split(".")[0]
        if short != host and len(short) >= 6:
            hosts.setdefault(short, label)
    ranked = sorted(processes, key=lambda n: (-processes[n], n))
    width = max(2, len(str(taken + len(ranked))))
    return hosts, {name: f"process-{i:0{width}d}" for i, name in enumerate(ranked, taken + 1)}


def sanitize(text, path, hosts, names, counts):
    """The text of one result file after the replacements. counts collects how many were made."""
    def count(key, n=1):
        counts[key] += n

    def process(m):
        new = names.get(m.group(2))
        if new is None:
            return m.group(0)
        count("process names")
        return m.group(1) + new + m.group(3) + m.group(4)

    def busiest(m):
        items = []
        for item in m.group(2).split(", "):
            part = re.fullmatch(r"(.*) (\d+(?:\.\d+)? s)", item)
            if part and part.group(1) in names:
                count("process names")
                item = f"{names[part.group(1)]} {part.group(2)}"
            items.append(item)
        return m.group(1) + ", ".join(items) + m.group(3)

    text = PROCESS.sub(process, text)
    text = BUSIEST.sub(busiest, text)
    for host in sorted(hosts, key=len, reverse=True):
        n = text.count(host)
        if n:
            count("host names", n)
            text = text.replace(host, hosts[host])
    text, n = EC2_HOST.subn(machine_of(path), text)
    count("host names", n)
    text, n = ROOT_PATH.subn("<ROOT>", text)
    count("paths of the working copy", n)
    text, n = HOME_PATH.subn("<HOME>", text)
    count("home directories", n)
    text, n = BATTERY.subn(r"\1(id removed)", text)
    count("battery identifiers", n)
    return text


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def recorded():
    """The stored hashes of the result files as their runs left them: path from the top -> SHA-256."""
    if not RECORD.exists():
        return {}
    return {name: digest for digest, name in (line.split("  ", 1) for line in RECORD.read_text().splitlines())}


def main():
    check = "--check" in sys.argv[1:]
    files = result_files()
    hosts, names = learn(files)
    counts, changed = collections.Counter(), []
    new_text = {}
    for p in files:
        text = read(p)
        if text is None:
            continue
        out = sanitize(text, p, hosts, names, counts)
        if out != text:
            changed.append(p)
            new_text[p] = out
    print(f"{len(files)} result files, {len(changed)} to change" if check else f"{len(files)} result files, {len(changed)} changed")
    for key in ("host names", "paths of the working copy", "home directories", "process names", "battery identifiers"):
        print(f"  {key}: {counts[key]}")
    print(f"  distinct host names: {len(hosts)}; distinct process names: {len(names)}")
    record = recorded()
    if check:
        listed = [p for p in files if p.relative_to(TOP).as_posix() in record]
        same = sum(1 for p in listed if sha(p) == record[p.relative_to(TOP).as_posix()])
        print(f"  listed in {RECORD.name}: {len(listed)}; of these, as recorded: {same}, rewritten: {len(listed) - same}")
        return
    for p in files:
        record.setdefault(p.relative_to(TOP).as_posix(), sha(p))
    lines = "".join(f"{digest}  {name}\n" for name, digest in sorted(record.items()))
    if not RECORD.exists() or RECORD.read_text() != lines:
        RECORD.write_text(lines)
    for p, text in new_text.items():
        with open(p, "w", encoding="utf-8", newline="") as f:
            f.write(text)


if __name__ == "__main__":
    main()
