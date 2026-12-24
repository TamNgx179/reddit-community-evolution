"""Ensure the published example stays separate from the blinded review."""

from scripts.render_observation_stress_case import choose_example, community_key, focal_graph


def condition(community, masked):
    return dict(feature_month="2018-04", label_month="2018-05", community_id=community,
                condition="reclustered" if masked else "zero", mask_rate=0.30 if masked else 0,
                mask_seed=42, size=4, label="" if masked else "grow",
                status="unresolved" if masked else "resolved", observed_internal_edges=1 if masked else 2)


def test_public_example_excludes_selected_review_cases():
    rows = [condition(community, masked) for community in ("A", "B") for masked in (False, True)]
    original, masked = choose_example(rows, {community_key(rows[0])})
    assert original["community_id"] == masked["community_id"] == "B"


def test_focal_graph_keeps_outside_contacts_as_visibility_only(tmp_path):
    edges = tmp_path / "R.csv"
    edges.write_text("source_user_id,target_user_id\na,b\na,x\nc,x\nx,y\n", encoding="utf-8")
    assert focal_graph(edges, ["a", "b", "c", "d"]) == ({"a", "b", "c"}, {("a", "b")})
