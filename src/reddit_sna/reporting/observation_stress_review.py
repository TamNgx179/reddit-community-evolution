"""Build isolated, blank reviewer packets for the observation stress diagnostic."""

from collections import Counter, defaultdict
import csv
from hashlib import sha256
from hmac import digest
import io
from itertools import cycle
import json
from pathlib import Path
import random
import re
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


CASE_COUNT = 12
CASE_KEY = ("reference_id", "feature_month", "community_id", "label_month", "label_reference_id")
STRATA = (
    ("changed", "ties"),
    ("changed", "no_ties"),
    ("unchanged", "ties"),
    ("unchanged", "no_ties"),
)
FORM_FIELDS = ("case_id", "reviewer", "human_label", "confidence", "rationale")
OBSERVATION_SCOPE = (
    "The target evidence is a restricted view of the reply graph. Absence of a retained edge "
    "or member does not establish inactivity or social dissolution. Authored-post activity "
    "and later months are outside this packet."
)
REVIEWER_GUIDE = """# Observation study diagnostic

Use the shared rubric v1.1. Review the focal source group from the source month to the target month.
Each person has a case-local alias. Source and target group aliases have no meaning across cases.
The packet shows related memberships and weighted reply edges incident to focal members within
those memberships. This slice excludes authored-post activity and later months.
Record a structural event or unresolved, a confidence level, and your reasoning.
Keep your decisions separate from the other reviewer's until both forms are locked.
"""
CASE_FIELDS = {
    "case_id", "source_month", "target_month", "focal_source", "source_groups",
    "target_groups", "source_focal_edges", "target_focal_edges", "observation_scope",
}


def _key(row):
    return tuple(row[field] for field in CASE_KEY)


def _outcome(row):
    return row["status"], row["label"]


def _pair_rows(rows, mask_seed, mask_rate):
    baseline, masked = {}, {}
    for row in rows:
        rate = float(row["mask_rate"])
        if row["condition"] == "zero" and rate == 0:
            table = baseline
        elif row["condition"] == "reclustered" and rate == mask_rate and int(row["mask_seed"]) == mask_seed:
            table = masked
        else:
            continue
        key = _key(row)
        if key in table:
            raise ValueError("Duplicate source key within a review condition")
        table[key] = row
    if not baseline or baseline.keys() != masked.keys():
        raise ValueError("Zero and masked cases must share an identical, nonempty source inventory")
    return baseline, masked


def _select(baseline, masked, seed):
    rng = random.Random(seed)
    by_stratum = {stratum: defaultdict(list) for stratum in STRATA}
    for key, row in sorted(masked.items()):
        retained = int(row["retained_internal_edges"])
        if retained < 0:
            raise ValueError("Retained edge counts must be nonnegative")
        stratum = ("changed" if _outcome(row) != _outcome(baseline[key]) else "unchanged",
                   "ties" if retained else "no_ties")
        by_stratum[stratum][row["label_month"]].append(key)
    population = {stratum: sum(map(len, months.values())) for stratum, months in by_stratum.items()}
    if sum(population.values()) < CASE_COUNT:
        raise ValueError("A diagnostic packet requires twelve distinct source cases")
    month_queues = {}
    for stratum, months in by_stratum.items():
        ordered_months = list(sorted(months))
        rng.shuffle(ordered_months)
        for cases in months.values():
            rng.shuffle(cases)
        month_queues[stratum] = cycle(ordered_months)

    selected = []
    selection = Counter()
    for stratum in cycle(STRATA):
        if len(selected) == CASE_COUNT:
            break
        if selection[stratum] == population[stratum]:
            continue
        # Take one case from each live month before taking another for this stratum.
        months = by_stratum[stratum]
        month = next(month_queues[stratum])
        while not months[month]:
            month = next(month_queues[stratum])
        selected.append((stratum, months[month].pop()))
        selection[stratum] += 1
    rng.shuffle(selected)
    counts = [
        {"outcome_change": stratum[0], "retained_ties": stratum[1],
         "available": population[stratum], "selected": selection[stratum]}
        for stratum in STRATA
    ]
    return selected, counts


def _focal_edges(edges, focal, users):
    relevant = {}
    for u, v, weight in edges:
        if u in users and v in users and (u in focal or v in focal):
            if weight <= 0 or weight != int(weight):
                raise ValueError("Reply graph weights must be positive integer counts")
            relevant[min(u, v), max(u, v)] = int(weight)
    return relevant


def _case(row, source_snapshot, target_snapshot, token_key, retained_ties):
    source_groups, source_edges = source_snapshot
    target_groups, target_edges = target_snapshot
    focal = source_groups[row["community_id"]]
    targets = sorted(cid for cid, users in target_groups.items() if users & focal)
    target_users = set().union(*(target_groups[cid] for cid in targets))
    predecessors = [row["community_id"]] + sorted(
        cid for cid, users in source_groups.items() if cid != row["community_id"] and users & target_users
    )
    source_users = set().union(*(source_groups[cid] for cid in predecessors))
    observed_source = _focal_edges(source_edges, focal, source_users)
    observed_target = _focal_edges(target_edges, focal, target_users)
    actual_retained = sum(u in focal and v in focal for u, v in observed_source.keys() & observed_target.keys())
    if retained_ties != actual_retained:
        raise ValueError("Review graph evidence does not reproduce the retained internal edge count")
    case_id = "case-" + digest(token_key, repr(_key(row)).encode(), "sha256").hex()[:20]

    def token(user):
        return "actor-" + digest(token_key, f"{case_id}:{user}".encode(), "sha256").hex()[:20]

    def edge_rows(edges):
        return sorted([*sorted((token(u), token(v))), weight] for (u, v), weight in edges.items())

    return {
        "case_id": case_id,
        "source_month": row["feature_month"],
        "target_month": row["label_month"],
        "focal_source": "source-0",
        "source_groups": {
            f"source-{idx}": sorted(map(token, source_groups[cid])) for idx, cid in enumerate(predecessors)
        },
        "target_groups": {
            f"target-{idx}": sorted(map(token, target_groups[cid])) for idx, cid in enumerate(targets)
        },
        "source_focal_edges": edge_rows(observed_source),
        "target_focal_edges": edge_rows(observed_target),
        "observation_scope": OBSERVATION_SCOPE,
    }


def validate_reviewer_cases(cases):
    """Reject fields outside the blind schema and references to non-aliased people."""
    if len(cases) != CASE_COUNT:
        raise ValueError("Reviewer packet must contain twelve cases")
    identifiers = set()
    for case in cases:
        if (set(case) != CASE_FIELDS or not re.fullmatch(r"case-[0-9a-f]{20}", case["case_id"])
                or case["case_id"] in identifiers or case["focal_source"] != "source-0"
                or case["observation_scope"] != OBSERVATION_SCOPE
                or not all(re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", case[key])
                           for key in ("source_month", "target_month"))):
            raise ValueError("Reviewer case contains unexpected fields, scope or identifiers")
        identifiers.add(case["case_id"])
        if not case["source_groups"].get("source-0"):
            raise ValueError("Reviewer case is missing focal membership")
        for side in ("source", "target"):
            groups = case[f"{side}_groups"]
            if any(not re.fullmatch(rf"{side}-[0-9]+", group) for group in groups):
                raise ValueError("Reviewer case contains an unaliased group")
            if any(not isinstance(members, list) or not members for members in groups.values()):
                raise ValueError("Reviewer case contains an invalid membership payload")
            users = {user for members in groups.values() for user in members}
            if any(not isinstance(user, str) or not re.fullmatch(r"actor-[0-9a-f]{20}", user) for user in users):
                raise ValueError("Reviewer case contains an unaliased person")
            for u, v, weight in case[f"{side}_focal_edges"]:
                if u not in users or v not in users or u >= v or type(weight) is not int or weight <= 0:
                    raise ValueError("Reviewer case contains an invalid edge")


def _json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def _reviewer_archive(path, reviewer, cases):
    form = io.StringIO(newline="")
    writer = csv.writer(form)
    writer.writerow(FORM_FIELDS)
    writer.writerows((case["case_id"], reviewer, "", "", "") for case in cases)
    with ZipFile(path, "x") as archive:
        for name, content in {
            "cases.json": _json_bytes(cases),
            "annotations.csv": form.getvalue().encode("utf-8"),
            "README.md": REVIEWER_GUIDE.encode("utf-8"),
        }.items():
            # Fixed entry metadata makes same-input replay byte reproducible.
            archive.writestr(ZipInfo(name), content, compress_type=ZIP_DEFLATED)
    return sha256(path.read_bytes()).hexdigest()


def prepare_observation_stress_review(rows, load_snapshot, output, *, token_key, mask_seed,
                                      sampling_seed, mask_rate=0.30, source_hashes=None):
    """Export blank diagnostics. The loader returns (groups, weighted edges) for one condition.

    Keep the token key outside all reviewer and report materials. Send the ZIPs separately and
    retain coordinator files privately. This packager creates no reviewer labels or agreement.
    """
    if not isinstance(token_key, bytes) or len(token_key) < 32:
        raise ValueError("Use a private tokenization key of at least 32 bytes")
    if not 0 < mask_rate < 1:
        raise ValueError("Review requires a positive mask rate below one")
    output = Path(output)
    if output.exists():
        raise FileExistsError(output)
    baseline, masked = _pair_rows(rows, mask_seed, mask_rate)
    selected, counts = _select(baseline, masked, sampling_seed)
    by_month = defaultdict(list)
    for index, (stratum, key) in enumerate(selected):
        by_month[(masked[key]["feature_month"], masked[key]["label_month"])].append((index, stratum, key))
    evidence, answers = {}, {}
    for (source_month, target_month), choices in sorted(by_month.items()):
        source = load_snapshot(source_month, 0.0, mask_seed)
        target = load_snapshot(target_month, mask_rate, mask_seed)
        # Keep monthly data in memory only once and make edge iterables reusable for each focal case.
        source = source[0], tuple(source[1])
        target = target[0], tuple(target[1])
        for index, stratum, key in choices:
            row = masked[key]
            case = _case(row, source, target, token_key, int(row["retained_internal_edges"]))
            evidence[index] = case
            answers[index] = {
                "case_id": case["case_id"],
                "original_key": dict(zip(CASE_KEY, key)),
                "clean_tracker": dict(zip(("status", "label"), _outcome(baseline[key]))),
                "masked_tracker": dict(zip(("status", "label"), _outcome(row))),
                "outcome_change": stratum[0],
                "retained_ties": stratum[1],
            }
    cases = [evidence[index] for index in range(CASE_COUNT)]
    validate_reviewer_cases(cases)
    coordinator = output / "coordinator"
    output.mkdir(parents=True, exist_ok=False)
    coordinator.mkdir()
    key_bytes = _json_bytes([answers[index] for index in range(CASE_COUNT)])
    (coordinator / "answer_key.json").write_bytes(key_bytes)
    assignments = {}
    for reviewer in ("reviewer_a", "reviewer_b"):
        name = reviewer + ".zip"
        assignments[name] = _reviewer_archive(output / name, reviewer, cases)
    manifest = {
        "status": "prepared_pending_annotation",
        "case_count": CASE_COUNT,
        "sampling_seed": sampling_seed,
        "mask_seed": mask_seed,
        "mask_rate": mask_rate,
        "strata": counts,
        "source_hashes": source_hashes or {},
        "sha256": {**assignments, "answer_key.json": sha256(key_bytes).hexdigest()},
        "sampling_scope": "Diagnostic case selection does not estimate population label accuracy.",
    }
    (coordinator / "manifest.json").write_bytes(_json_bytes(manifest))
    return manifest
