"""Deterministic display reduction and retrospective comparison view models.

The full graph remains in the verified bundle. Coordinates and samples belong
only to presentation and never enter features, labels or reported model scores.
"""
from collections import Counter, defaultdict
import hashlib
import math

PALETTE = ("#2563eb", "#0f766e", "#a16207", "#7e22ce", "#be185d", "#0369a1", "#b45309", "#4d7c0f")


def _rank(value):
    return hashlib.sha256(("display-42:" + value).encode()).hexdigest()


def _position(value, scale=150):
    """Stable sphere anchors: geometry encodes no social-distance claim."""
    # Domain-separate layout from sample ranking: selecting the smallest rank
    # must not also select a tiny azimuth sector on the display sphere.
    raw = hashlib.sha256(('layout-42:' + value).encode()).digest()
    u = int.from_bytes(raw[:4], "big") / (2**32 - 1)
    v = int.from_bytes(raw[4:8], "big") / (2**32 - 1)
    radius = scale * (0.45 + 0.55 * int.from_bytes(raw[8:12], "big") / (2**32 - 1))
    theta, z = 2 * math.pi * u, 2 * v - 1
    return [round(radius * math.sqrt(1-z*z) * math.cos(theta), 4),
            round(radius * math.sqrt(1-z*z) * math.sin(theta), 4), round(radius*z, 4)]


def _color(token):
    return PALETTE[int(_rank(token)[:8], 16) % len(PALETTE)]


def _family(cohort, anchor_month, community):
    """Follow archived branches in both directions, not equal local IDs."""
    groups = {m: set() for m in cohort["months"]}
    groups[anchor_month].add(community)
    index = cohort["months"].index(anchor_month)
    for month in cohort["months"][index:]:
        for link in cohort["links"]:
            if link["feature_month"] == month and link["community_id"] in groups[month]:
                groups[link["label_month"]].add(link["target_community_id"])
    for month in reversed(cohort["months"][:index+1]):
        for link in cohort["links"]:
            if link["label_month"] == month and link["target_community_id"] in groups[month]:
                groups[link["feature_month"]].add(link["community_id"])
    return groups


def prepare_cohort(cohort):
    """Index immutable numerical evidence once, for many community selections."""
    months = cohort['months']
    snapshots = {s['month']:s for s in cohort['snapshots']}
    labels = {(r["feature_month"], r["community_id"]): r for r in cohort["labels"]}
    members_by_month, internal_by_month, all_edge_sets = {}, {}, {}
    link_index, pair_index = defaultdict(list), defaultdict(list)
    for link in cohort["links"]:
        link_index[link["feature_month"], link["community_id"]].append(link)
    for pair in cohort["inclusion_pairs"]:
        pair_index[pair["feature_month"], pair["community_id"]].append(pair)
    for month,snap in snapshots.items():
        groups, internal = defaultdict(set), defaultdict(set)
        owners = dict(snap["nodes"])
        for uid,cid in snap["nodes"]:
            groups[cid].add(uid)
        for a,b,w in snap["edges"]:
            if owners[a] == owners[b]:
                internal[owners[a]].add((a,b) if a<b else (b,a))
        members_by_month[month], internal_by_month[month] = groups, internal
        all_edge_sets[month] = {(a,b) if a<b else (b,a) for a,b,w in snap["edges"]}
    # Inherit a display color only for an unambiguous one-to-one tracking link.
    colors, centers, positions = {}, {}, {}
    for month in months:
        incoming = Counter(r["target_community_id"] for r in cohort["links"] if r["label_month"] == month)
        for cid in snapshots[month]["communities"]:
            previous = [r for r in cohort["links"] if r["label_month"] == month and r["target_community_id"] == cid]
            inherited = None
            center = None
            if incoming[cid] == 1:
                p = previous[0]
                prior_out = sum(r["feature_month"] == p["feature_month"] and r["community_id"] == p["community_id"] for r in cohort["links"])
                if prior_out == 1:
                    inherited = colors[(p["feature_month"], p["community_id"])]
                    center = centers[(p["feature_month"], p["community_id"])]
            colors[month, cid] = inherited or _color(cohort["id"] + ":" + month + ":" + cid)
            centers[month,cid] = center or _position(cohort["id"] + ":" + month + ":" + cid)
        for uid, cid in snapshots[month]["nodes"]:
            if uid not in positions:
                center = centers[month,cid]
                offset = _position(uid, 34)
                positions[uid] = [round(a+b, 4) for a, b in zip(center, offset)]
    return dict(identity=(cohort['id'],cohort['reference_id'],cohort['label_reference_id'],tuple(months)),labels=labels, members=members_by_month, internal=internal_by_month,
                edges=all_edge_sets, links=link_index, pairs=pair_index,
                colors=colors, centers=centers, positions=positions)


def build_view(bundle_id, cohort, selection=None, *, max_nodes=500, max_edges=2000, prepared=None):
    """Build a bounded multi-frame component payload with full evidence counts."""
    if type(max_nodes) is not int or not 1 <= max_nodes <= 500 or type(max_edges) is not int or not 1 <= max_edges <= 2000:
        raise ValueError("Display budgets must be within 500 nodes and 2000 edges")
    months = cohort["months"]
    snapshots = {s["month"]: s for s in cohort["snapshots"]}
    if selection:
        if (selection.get("bundle_id") != bundle_id or selection.get("cohort_id") != cohort["id"]
                or selection.get("month") not in snapshots
                or selection.get("community_id") not in snapshots[selection["month"]]["communities"]):
            raise ValueError("Selection belongs to a different bundle, cohort or community")
        family = _family(cohort, selection["month"], selection["community_id"])
    else:
        family = None
    context = prepared if prepared is not None else prepare_cohort(cohort)
    if context['identity'] != (cohort['id'],cohort['reference_id'],cohort['label_reference_id'],tuple(months)):
        raise ValueError('Prepared index belongs to another cohort or period')
    labels, members_by_month, internal_by_month = context['labels'], context['members'], context['internal']
    all_edge_sets, link_index, pair_index = context['edges'], context['links'], context['pairs']
    colors, centers, positions = context['colors'], context['centers'], context['positions']
    # Transport request IDs are deliberately excluded from display/cache identity.
    if selection:
        selection = {k:selection[k] for k in ('bundle_id','cohort_id','month','community_id')}
    candidate_ids = set()
    if family is not None:
        candidate_ids = {uid for s in snapshots.values() for uid, cid in s["nodes"] if cid in family[s["month"]]}
    anchor_members = members_by_month[selection['month']][selection['community_id']] if selection else set()
    selected_ids = set(sorted(candidate_ids, key=lambda u:(u not in anchor_members,_rank(u)))[:max_nodes])
    frames = []
    for index, month in enumerate(months):
        snap = snapshots[month]
        owners = dict(snap["nodes"])
        previous = snapshots[months[index-1]] if index else None
        prior_owners = dict(previous["nodes"]) if previous else {}
        observed_next = set(dict(snapshots[months[index+1]]["nodes"])) if index < len(months)-1 else set()
        details = context.get('details', {}).get(month)
        if details is None:
            details = []
            for cid, size in sorted(snap["communities"].items(), key=lambda x: (-x[1], x[0])):
                label = labels.get((month, cid))
                detail = dict(id=cid, key=[cohort["reference_id"], month, cid], size=size,
                              color=colors[month, cid], label=label["label"] if label else None,
                              status=label["status"] if label else "loaded_range_boundary",
                              reason=label["reason"] if label else "Next snapshot is outside the loaded range",
                              label_reference_id=cohort["label_reference_id"], successors=[], pairs=[],
                              forecast=None)
                detail["sample_key"] = {k: label[k] for k in ("reference_id", "feature_month", "community_id", "label_month", "label_reference_id")} if label else None
                for link in link_index[month,cid]:
                    tid = link["target_community_id"]
                    detail["successors"].append(dict(id=tid, size=snapshots[link["label_month"]]["communities"][tid],
                        score=link["match_score"], month=link["label_month"]))
                for pair in pair_index[month,cid]:
                    detail["pairs"].append({k: pair[k] for k in ("target_community_id", "shared_members", "inclusion_forward", "inclusion_backward", "accepted")})
                if index < len(months)-1:
                    current_members = members_by_month[month][cid]
                    next_members = set().union(*(members_by_month[months[index+1]][r["id"]] for r in detail["successors"]))
                    current_edges = internal_by_month[month][cid]
                    retained_edges = current_edges & all_edge_sets[months[index+1]]
                    detail["comparison"] = dict(retained_members=len(current_members & next_members),
                        members_not_in_successors=len(current_members-next_members),
                        incoming_members=len(next_members-current_members),
                        old_members_still_observed=len(current_members & observed_next),
                        internal_edges=len(current_edges), retained_internal_edges=len(retained_edges),
                        lost_internal_edges=len(current_edges-retained_edges))
                details.append(detail)
            context.setdefault('details', {})[month] = details
        if family is None:
            visible = set(sorted(snap["communities"], key=lambda c:(-snap["communities"][c], c))[:max_nodes])
            nodes = [dict(id=month+":"+c, community_id=c, label="Community "+c, size=snap["communities"][c],
                          color=colors[month,c], position=centers[month,c], change="observed") for c in sorted(visible)]
            aggregate = defaultdict(float)
            for a,b,w in snap["edges"]:
                ca, cb = owners[a], owners[b]
                if ca != cb:
                    aggregate[tuple(sorted((ca,cb)))] += w
            links = [dict(source=month+":"+a, target=month+":"+b, weight=w, change="observed")
                     for (a,b),w in sorted(aggregate.items(),key=lambda x:(-x[1],x[0])) if a in visible and b in visible][:max_edges]
            full_nodes, full_edges = len(snap["communities"]), len(aggregate)
            representation = "community_aggregate"
        else:
            full_members = {u for u,c in snap["nodes"] if c in family[month]}
            display_members = full_members & selected_ids
            nodes = [dict(id=u, community_id=owners[u], label=u, size=1, color=colors[month,owners[u]],
                          position=positions[u], change="retained" if u in prior_owners else "new" if previous else "observed") for u in sorted(display_members)]
            all_edges = [(a,b,w) for a,b,w in snap["edges"] if a in full_members and b in full_members] if full_members else []
            previous_edges = all_edge_sets[months[index-1]] if previous else set()
            filtered = [(a,b,w) for a,b,w in all_edges if a in display_members and b in display_members]
            links = [dict(source=a,target=b,weight=w,change="retained" if ((a,b) if a<b else (b,a)) in previous_edges else "new" if previous else "observed")
                     for a,b,w in sorted(filtered,key=lambda e:(-e[2],e[0],e[1]))[:max_edges]]
            full_nodes, full_edges = len(full_members), len(all_edges)
            representation = "user_graph"
        prior_display = {r["id"] for r in frames[-1]["nodes"]} if frames else set()
        now_display = {r["id"] for r in nodes}
        counts = Counter(r["status"] for r in details)
        frames.append(dict(month=month, graph_reference=snap["graph_reference"], nodes=nodes, links=links,
            counts=snap["counts"], shown=dict(nodes=len(nodes),edges=len(links)),
            scope_counts=dict(nodes=full_nodes,edges=full_edges), sampled=len(nodes)<full_nodes or len(links)<full_edges,
            representation=representation, communities=details,
            focus_groups=sorted(family[month]) if family is not None else [],
            absent_display_ids=sorted(prior_display-now_display) if representation=="user_graph" else [],
            statuses=dict(counts)))
        if family is not None and not family[month]:
            # Tracker continuity and observed user presence are distinct evidence.
            # Retain the original tracked frame untouched and attach context only.
            observed = anchor_members & set(owners)
            visible = observed & selected_ids
            context_nodes = [dict(id=u,community_id=owners[u],label=u,size=1,
                color=colors[month,owners[u]],position=positions[u],change='observed elsewhere') for u in sorted(visible)]
            context_edges = [(a,b,w) for a,b,w in snap['edges'] if a in observed and b in observed]
            context_links = [dict(source=a,target=b,weight=w,change='observed') for a,b,w in
                sorted(context_edges,key=lambda e:(-e[2],e[0],e[1])) if a in visible and b in visible][:max_edges]
            frames[-1]['member_context']=dict(nodes=context_nodes,links=context_links,
                anchor_month=selection['month'],anchor_members=len(anchor_members),observed_members=len(observed),
                scope_counts=dict(nodes=len(observed),edges=len(context_edges)),
                sampled=len(context_nodes)<len(observed) or len(context_links)<len(context_edges))
    return dict(bundle_id=bundle_id, cohort_id=cohort["id"], title=cohort["title"],
        dataset_kind=cohort["dataset_kind"], contexts=cohort["contexts"], months=months,
        frames=frames, selection=selection, initial_month=selection["month"] if selection else months[0],
        sampling=dict(seed=42,max_nodes=max_nodes,max_edges=max_edges,policy="Stable hashed user union, induced edges by descending weight and endpoint tie-break"),
        layout_note="Fixed retrospective display anchors. Position is not social distance or a forecasting feature.",
        graph_note="Undirected weighted reply network. Subreddits are contexts, not detected communities.")
