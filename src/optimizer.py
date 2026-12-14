from .rules import dataset, as_team
from rsbp_team.search import search_teams, verify_result


def recommend(snap, mode="compact", top_n=10):
    ds = dataset(snap)
    result = search_teams(
        ds, snap.project_id, snap.scenario_id, snap.max_team_size, mode, top_n
    )
    rows = []
    for r in result.results:
        ev, rs = verify_result(ds, snap.project_id, r, snap.scenario_id)
        rows.append(as_team(ds, ev, rs.w))
    return rows
