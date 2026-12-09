"""Portable, hash-bound graph evidence. No training or tracker execution.

Source stages are verified before reading an allowlist of modelling artifacts.
User aliases are scoped to a cohort and never accompanied by a reverse lookup.
This is pseudonymized graph data, not a claim of formal anonymization.
"""
from collections import Counter
import csv
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path, PurePosixPath
import re
import stat
import tempfile
import zipfile

from reddit_sna.contracts import next_month

EVENTS = ("stable", "grow", "shrink", "merge", "split", "dissolve")
SCHEMA = 1
MAX_UNPACKED = 256 * 1024 * 1024
KEY = ("reference_id", "feature_month", "community_id", "label_month", "label_reference_id")


def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def json_bytes(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def safe_path(root, name):
    """Validate portable relative paths before opening any payload."""
    if not isinstance(name, str) or not name or "\\" in name or ":" in name:
        raise ValueError("Invalid relative artifact path")
    parts = name.split("/")
    if any(p in ("", ".", "..") or p.rstrip(" .") != p for p in parts):
        raise ValueError("Unsafe artifact path")
    if any(re.fullmatch(r"(?i)(con|prn|aux|nul|com[1-9]|lpt[1-9])(\..*)?", p) for p in parts):
        raise ValueError("Reserved artifact path")
    result = (Path(root) / PurePosixPath(name)).resolve()
    if not result.is_relative_to(Path(root).resolve()):
        raise ValueError("Artifact path escapes its root")
    return result


def verified_stage(path):
    """Verify the entire sealed stage, while exporting only explicit fields."""
    path = Path(path).resolve()
    info = json.loads((path / "complete.json").read_text(encoding="utf-8"))
    if info.get("status") != "complete" or not info.get("artifact_hashes"):
        raise ValueError("Source stage is incomplete")
    actual = {p.relative_to(path).as_posix() for p in path.rglob("*")
              if p.is_file() and p != path / "complete.json"}
    if actual != set(info["artifact_hashes"]):
        raise ValueError("Source stage inventory differs")
    for name, expected in info["artifact_hashes"].items():
        if sha(safe_path(path, name)) != expected:
            raise ValueError("Source stage hash mismatch")
    return info


def _csv(path):
    with Path(path).open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        if not reader.fieldnames or len(set(reader.fieldnames)) != len(reader.fieldnames):
            raise ValueError("Invalid CSV header")
        result = list(reader)
    if any(None in row or any(v is None for v in row.values()) for row in result):
        raise ValueError("Malformed CSV record")
    return result


def _complete(root, stage, expected=None):
    candidates = sorted((root / "stages" / stage).glob("attempt-*"), reverse=True)
    for candidate in candidates:
        marker = candidate / "complete.json"
        if marker.is_file() and (expected is None or sha(marker) == expected):
            return candidate, verified_stage(candidate)
    raise ValueError(f"No sealed source matches the declared {stage}")


def _sample_key(row):
    values = tuple(row.get(k, "") for k in KEY)
    if any(not isinstance(v, str) or not v or v != v.strip() for v in values):
        raise ValueError("Incomplete sample key")
    if next_month(values[1]) != values[3]:
        raise ValueError("Target month must follow feature month")
    return values


def export_cohort(root, cohort_id, title, months):
    """Read a sealed study and produce one identity-scoped display dataset."""
    root = Path(root)
    if not re.fullmatch(r"[a-z][a-z0-9-]{0,63}", cohort_id):
        raise ValueError("Invalid cohort identifier")
    if len(months) < 2 or len(set(months)) != len(months):
        raise ValueError("At least two unique consecutive months are required")
    if any(next_month(a) != b for a, b in zip(months, months[1:])):
        raise ValueError("Missing or unordered interior month")
    samples, meta = _complete(root, "evaluation-samples")
    reference, label_ref = meta["reference_id"], meta["label_reference_id"]
    provenance = {"samples_manifest_sha256": sha(samples / "complete.json"), "months": {}}
    snapshots, aliases, raw_groups = [], {}, {}

    def alias(uid):
        # Cohort domain separation prevents an ID from crossing dataset scopes.
        token = "u-" + hashlib.sha256((cohort_id + ":" + uid).encode()).hexdigest()[:20]
        if token in aliases and aliases[token] != uid:
            raise ValueError("Display alias collision")
        aliases[token] = uid
        return token

    for month in months:
        expected = meta.get("input_month_manifests", {}).get(month)
        if expected is None:
            raise ValueError("Study does not bind the selected source month")
        source, complete = _complete(root, "month-" + month, expected)
        if complete.get("month") != month:
            raise ValueError("Stage month mismatch")
        graph = json.loads((source / "snapshots.json").read_text(encoding="utf-8"))
        detection = json.loads((source / "detection.json").read_text(encoding="utf-8"))
        if (graph["graph_protocol"] != "reply-r-v3-order1" or detection["canonical_seed"] != 0 or detection["gamma"] != 1.0
                or detection["graph_reference"] != graph["graph_reference"]
                or set(graph["declared_corpora"]) != set(meta["context_corpora"])):
            raise ValueError("Graph, partition or corpus reference mismatch")
        member_rows = _csv(source / f"memberships/{month}/membership-seed0.csv")
        members, membership_refs = {}, set()
        for row in member_rows:
            if row["month"] != month or not row["user_id"] or not row["community_id"] or row["user_id"] in members:
                raise ValueError("Duplicate or inconsistent membership")
            members[row["user_id"]] = row["community_id"]
            membership_refs.add(row["reference_id"])
        if len(membership_refs) > 1:
            raise ValueError("Mixed membership references")
        canonical = [r for r in detection["months"] if r["month"] == month]
        runs = [r for r in canonical[0]["runs"] if r["seed"] == 0] if len(canonical) == 1 else []
        if len(runs) != 1 or (members and membership_refs != {runs[0]["reference_id"]}):
            raise ValueError("Membership does not match the canonical detector run")
        edges, seen, endpoints = [], set(), set()
        for row in _csv(source / f"snapshots/{month}/R.csv"):
            a, b, weight = row["source_user_id"], row["target_user_id"], float(row["weight"])
            pair = tuple(sorted((a, b)))
            if (row["month"] != month or a == b or pair in seen or a not in members or b not in members
                    or not math.isfinite(weight) or weight <= 0):
                raise ValueError("Invalid weighted graph edge")
            seen.add(pair)
            endpoints.update(pair)
            edges.append([alias(pair[0]), alias(pair[1]), weight])
        if set(members) != endpoints:
            raise ValueError("Memberships do not cover exactly the graph endpoints")
        summary = graph["months"][0]
        if summary["month"] != month or summary["reply_endpoints"] != len(members) or summary["undirected_edges"] != len(edges):
            raise ValueError("Graph counts differ from the sealed source")
        sizes = dict(sorted(Counter(members.values()).items()))
        raw_groups[month] = sizes
        snapshots.append(dict(month=month, graph_reference=graph["graph_reference"],
            graph_id=summary["graph_id"], membership_reference=next(iter(membership_refs), None),
            nodes=[[alias(uid), cid] for uid, cid in sorted(members.items())],
            edges=sorted(edges), communities=sizes,
            counts=dict(nodes=len(members), edges=len(edges), communities=len(sizes),
                        isolates=summary["isolates"], observed_users=summary["observed_users"])))
        provenance["months"][month] = dict(manifest_sha256=expected,
            graph_reference=graph["graph_reference"], source_files_sha256=complete["artifact_hashes"])
    labels, keys = [], set()
    for row in _csv(samples / "labels.csv"):
        if row["feature_month"] not in months or row["label_month"] not in months:
            continue
        key = _sample_key(row)
        if key in keys or key[0] != reference or key[4] != label_ref:
            raise ValueError("Duplicate or mismatched label reference")
        keys.add(key)
        if row["community_id"] not in raw_groups[row["feature_month"]]:
            raise ValueError("Label community is absent from its graph")
        label = row["label"] or None
        if label not in (*EVENTS, None) or row["eligible"] not in ("0", "1") or (row["eligible"] == "1") != (label is not None):
            raise ValueError("Invalid label eligibility")
        labels.append({**dict(zip(KEY, key)), "label": label, "reason": row["reason"],
                       "status": "resolved" if label else "censored" if "censored" in row["reason"] else "unresolved"})
    expected_keys = {(reference, m, cid, next_month(m), label_ref) for m in months[:-1] for cid in raw_groups[m]}
    if keys != expected_keys:
        raise ValueError("Label inventory does not cover every loaded transition")
    links, link_keys = [], set()
    no_successor = set()
    for row in _csv(samples / "tracking.csv"):
        if row["feature_month"] not in months or row["label_month"] not in months:
            continue
        key = _sample_key(row)
        target = row["target_community_id"]
        # Archived tracking tables explicitly encode no-successor rows with an
        # empty target and zero score. They are evidence, not graph links.
        if not target:
            if key not in keys or float(row["match_score"]) != 0 or key in no_successor:
                raise ValueError("Invalid no-successor record")
            no_successor.add(key)
            continue
        if key not in keys or target not in raw_groups[row["label_month"]] or (*key, target) in link_keys:
            raise ValueError("Invalid or duplicate tracking link")
        score = float(row["match_score"])
        if not math.isfinite(score) or not 0 <= score <= 1:
            raise ValueError("Invalid tracking score")
        link_keys.add((*key, target))
        links.append(dict(feature_month=key[1], community_id=key[2], label_month=key[3],
                          target_community_id=target, match_score=score))
    if any(tuple(k[:5]) in no_successor for k in link_keys):
        raise ValueError("A source cannot have both an accepted and absent successor")
    provenance["no_successor_records"] = len(no_successor)
    pairs, pair_keys = [], set()
    for row in _csv(samples / "inclusion_pairs.csv"):
        if row["feature_month"] not in months or row["label_month"] not in months:
            continue
        values = [float(row[k]) for k in ("inclusion_forward", "inclusion_backward")]
        k = (row["feature_month"], row["source_community_id"], row["target_community_id"])
        if (k in pair_keys or next_month(k[0]) != row["label_month"] or k[1] not in raw_groups[k[0]]
                or k[2] not in raw_groups[row["label_month"]] or row["accepted"] not in ("0", "1")
                or any(not math.isfinite(v) or not 0 <= v <= 1 for v in values)):
            raise ValueError("Invalid inclusion evidence")
        pair_keys.add(k)
        pairs.append(dict(feature_month=k[0], community_id=k[1], label_month=row["label_month"],
            target_community_id=k[2], shared_members=int(row["shared_members"]),
            inclusion_forward=values[0], inclusion_backward=values[1], accepted=int(row["accepted"])))
    return dict(id=cohort_id, title=title, dataset_kind="real", months=list(months),
        contexts=list(meta["context_corpora"]), reference_id=reference, label_reference_id=label_ref,
        graph_protocol="reply-r-v3-order1", detector_seed=0, gamma=1.0,
        snapshots=snapshots, labels=labels, links=links, inclusion_pairs=pairs, predictions=[],
        provenance=provenance, alias_policy="cohort-scoped-sha256-display-v1-no-reverse-map")


def validate_cohort(cohort):
    """Validate received numerical data independently of the source adapters."""
    months = cohort["months"]
    if not re.fullmatch(r"[a-z][a-z0-9-]{0,63}", cohort["id"]):
        raise ValueError("Invalid received cohort identifier")
    if len(months) < 2 or any(next_month(a) != b for a, b in zip(months, months[1:])):
        raise ValueError("Cohort months must be consecutive")
    if cohort["dataset_kind"] not in ("real", "synthetic") or cohort["detector_seed"] != 0:
        raise ValueError("Unsupported dataset kind or detector seed")
    if [r["month"] for r in cohort["snapshots"]] != months:
        raise ValueError("Snapshot inventory does not match months")
    groups = {}
    for frame in cohort["snapshots"]:
        if (any(type(v) is not int or v < 0 for v in frame["counts"].values())
                or frame["counts"]["communities"] != len(frame["communities"])
                or not frame["graph_reference"] or (frame["nodes"] and not frame["membership_reference"])):
            raise ValueError("Invalid received counts or references")
        mapping = dict(frame["nodes"])
        if len(mapping) != len(frame["nodes"]) or any(not re.fullmatch(r"u-[0-9a-f]{20}", u) for u in mapping):
            raise ValueError("Duplicate or invalid display identity")
        if dict(Counter(mapping.values())) != frame["communities"] or len(mapping) != frame["counts"]["nodes"]:
            raise ValueError("Community or node counts disagree")
        seen, endpoints = set(), set()
        for a, b, weight in frame["edges"]:
            key = tuple(sorted((a, b)))
            if a == b or key in seen or a not in mapping or b not in mapping or type(weight) not in (int, float) or not math.isfinite(weight) or weight <= 0:
                raise ValueError("Invalid received edge")
            seen.add(key)
            endpoints.update(key)
        if endpoints != set(mapping) or len(seen) != frame["counts"]["edges"]:
            raise ValueError("Received graph endpoint/count mismatch")
        if frame["counts"]["observed_users"] != len(mapping) + frame["counts"]["isolates"]:
            raise ValueError("Observation counts disagree")
        groups[frame["month"]] = frame["communities"]
    expected = {(cohort["reference_id"], m, c, next_month(m), cohort["label_reference_id"])
                for m in months[:-1] for c in groups[m]}
    actual = set()
    for row in cohort["labels"]:
        key = _sample_key(row)
        if key in actual or key not in expected or row["label"] not in (*EVENTS, None):
            raise ValueError("Received label key mismatch")
        if row["status"] != ("resolved" if row["label"] else "censored" if "censored" in row["reason"] else "unresolved"):
            raise ValueError("Received label status mismatch")
        actual.add(key)
    if actual != expected:
        raise ValueError("Incomplete received labels")
    seen = set()
    for row in cohort["links"]:
        key = (row["feature_month"], row["community_id"], row["label_month"], row["target_community_id"])
        if (key in seen or key[0] not in groups or key[2] not in groups or next_month(key[0]) != key[2]
                or key[1] not in groups[key[0]] or key[3] not in groups[key[2]]
                or not math.isfinite(row["match_score"]) or not 0 <= row["match_score"] <= 1):
            raise ValueError("Invalid received lineage")
        seen.add(key)
    pairs_seen, accepted = set(), set()
    for row in cohort["inclusion_pairs"]:
        key = (row["feature_month"], row["community_id"], row["label_month"], row["target_community_id"])
        if (key in pairs_seen or key[0] not in groups or key[2] not in groups or next_month(key[0]) != key[2]
                or key[1] not in groups[key[0]] or key[3] not in groups[key[2]]
                or type(row["shared_members"]) is not int
                or not 0 <= row["shared_members"] <= min(groups[key[0]][key[1]], groups[key[2]][key[3]])
                or row["accepted"] not in (0, 1)
                or any(type(row[k]) not in (int, float) or not math.isfinite(row[k]) or not 0 <= row[k] <= 1
                       for k in ("inclusion_forward", "inclusion_backward"))):
            raise ValueError("Invalid received inclusion evidence")
        pairs_seen.add(key)
        if row["accepted"]:
            accepted.add(key)
    if accepted != seen:
        raise ValueError("Accepted inclusion pairs disagree with archived lineage")
    if cohort["predictions"]:
        raise ValueError("This bundle schema exports no unchecked forecast rows")
    return cohort


def export_bundle(cohorts, output):
    """Atomically write a self-contained ZIP after validating all cohorts."""
    output = Path(output)
    if output.exists():
        raise FileExistsError(output)
    if not cohorts or len({c["id"] for c in cohorts}) != len(cohorts):
        raise ValueError("A unique nonempty cohort catalog is required")
    files = {}
    for cohort in cohorts:
        validate_cohort(cohort)
        name = f'cohorts/{cohort["id"]}.json'
        safe_path(Path.cwd(), name)
        files[name] = json_bytes(cohort)
    hashes = {name: hashlib.sha256(value).hexdigest() for name, value in files.items()}
    bundle_id = hashlib.sha256(json_bytes(hashes)).hexdigest()
    manifest = dict(schema_version=SCHEMA, bundle_id=bundle_id,
        created_utc=datetime.now(timezone.utc).isoformat(), files_sha256=hashes,
        cohorts=[dict(id=c["id"], title=c["title"], months=c["months"], dataset_kind=c["dataset_kind"]) for c in cohorts],
        scope="Retrospective observed reply networks. No live Reddit API or model training.",
        display_policy=dict(max_nodes=500, max_edges=2000, seed=42, layout="fixed-retrospective-display-anchors-v1"))
    files["manifest.json"] = json_bytes(manifest)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temporary:
        staged = Path(temporary) / "bundle.zip"
        with zipfile.ZipFile(staged, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for name, data in sorted(files.items()):
                archive.writestr(name, data)
        if staged.stat().st_size > 50 * 1024 * 1024:
            raise ValueError("Bundle exceeds the declared 50 MiB delivery budget")
        read_bundle(staged)
        # Exclusive creation makes an accidental concurrent overwrite impossible.
        with output.open("xb") as stream:
            stream.write(staged.read_bytes())
    return dict(**manifest, archive_sha256=sha(output), archive_bytes=output.stat().st_size)


def read_bundle(path):
    """Verify CRC, inventory, hashes and semantics before returning any UI data."""
    files, total = {}, 0
    with zipfile.ZipFile(path) as archive:
        for entry in archive.infolist():
            safe_path(Path.cwd(), entry.filename)
            mode = entry.external_attr >> 16
            if entry.is_dir() or entry.filename.casefold() in {n.casefold() for n in files} or stat.S_IFMT(mode) not in (0, stat.S_IFREG):
                raise ValueError("Duplicate or non-file archive member")
            total += entry.file_size
            if total > MAX_UNPACKED or entry.flag_bits & 1:
                raise ValueError("Encrypted or oversized archive")
            files[entry.filename] = archive.read(entry)
    manifest = json.loads(files["manifest.json"])
    hashes = manifest["files_sha256"]
    if manifest["schema_version"] != SCHEMA or set(files) != {"manifest.json", *hashes}:
        raise ValueError("Unexpected bundle inventory or schema")
    if manifest["bundle_id"] != hashlib.sha256(json_bytes(hashes)).hexdigest():
        raise ValueError("Bundle identity mismatch")
    for name, expected in hashes.items():
        if hashlib.sha256(files[name]).hexdigest() != expected:
            raise ValueError("Bundle hash mismatch")
    catalog = manifest["cohorts"]
    if not catalog or len({c["id"] for c in catalog}) != len(catalog):
        raise ValueError("Duplicate or empty bundle catalog")
    if set(hashes) != {f'cohorts/{c["id"]}.json' for c in catalog}:
        raise ValueError("Catalog does not match payloads")
    cohorts = {}
    for item in catalog:
        cohort = validate_cohort(json.loads(files[f'cohorts/{item["id"]}.json']))
        if any(cohort[k] != item[k] for k in ("id", "title", "months", "dataset_kind")):
            raise ValueError("Cohort catalog metadata mismatch")
        cohorts[cohort["id"]] = cohort
    return dict(manifest=manifest, cohorts=cohorts)
