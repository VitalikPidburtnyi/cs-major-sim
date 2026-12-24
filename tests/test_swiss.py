import random

import pytest

from cs_major_sim.brackets import (
    _determine_match_pairs,
    generate_next_round,
    rank_qualified_teams,
)
from cs_major_sim.errors import RoundError
from cs_major_sim.models import Round, Swiss, Team

EXPECTED_MATCHUPS = [
    [(1, 9), (2, 10), (3, 11), (4, 12), (5, 13), (6, 14), (7, 15), (8, 16)],
    [(1, 8), (2, 7), (3, 6), (4, 5), (9, 16), (10, 15), (11, 14), (12, 13)],
    [(1, 4), (2, 3), (5, 12), (6, 11), (7, 10), (8, 9), (13, 16), (14, 15)],
    [(3, 8), (4, 7), (5, 6), (9, 14), (10, 13), (11, 12)],
    [(6, 10), (7, 9), (8, 11)],
]

EXPECTED_FORMATS = [
    ["Bo1"] * 8,
    ["Bo1"] * 8,
    ["Bo3"] * 2 + ["Bo1"] * 4 + ["Bo3"] * 2,
    ["Bo3"] * 6,
    ["Bo3"] * 3,
]


def make_teams(team_count: int) -> list[Team]:
    return [Team(f"Team {i}", f"T{i}", i) for i in range(1, team_count + 1)]


def add_finished_round(s: Swiss, r: Round) -> None:
    s.add_round(r)
    for m in r.matches:
        m.winner = m.teams[0]
    assert r.is_finished()


def apply_winners(s: Swiss, winner_ids: set[int]):
    r = generate_next_round(s)
    s.add_round(r)
    for m in r.matches:
        m.winner = next(t for t in m.teams if t.id in winner_ids)
    assert r.is_finished()


def test_swiss_previous_round_unfinished():
    teams = make_teams(16)
    s = Swiss("Stage 1", teams)
    r1 = generate_next_round(s)
    s.add_round(r1)

    for m in r1.matches[:-1]:
        m.winner = m.teams[0]
    assert not r1.is_finished()

    with pytest.raises(RoundError, match="round is not complete"):
        generate_next_round(s)


def test_swiss_already_finished():
    teams = make_teams(16)
    s = Swiss("Stage 1", teams)

    for _ in range(5):
        add_finished_round(s, generate_next_round(s))
    assert s.is_finished()

    with pytest.raises(RuntimeError, match="is already finished"):
        generate_next_round(s)


def test_swiss_basic_bracket_cohesion():
    teams = make_teams(16)
    s = Swiss("Stage 1", teams)

    for round_number in range(5):
        r = generate_next_round(s)
        actual_matchups = [(m.teams[0].id, m.teams[1].id) for m in r.matches]
        actual_formats = [m.match_format for m in r.matches]
        assert actual_matchups == EXPECTED_MATCHUPS[round_number]
        assert actual_formats == EXPECTED_FORMATS[round_number]
        add_finished_round(s, r)

    assert s.is_finished()
    assert len(s.qualified_teams) == 8
    assert len(s.eliminated_teams) == 8
    assert rank_qualified_teams(s) == teams[:8]


def test_swiss_elaborate_bracket_cohesion():
    for rng_seed in range(50):
        rng = random.Random(rng_seed)
        teams = make_teams(16)
        s = Swiss("Stage 1", teams)

        for _ in range(5):
            r = generate_next_round(s)
            s.add_round(r)
            for m in r.matches:
                t1, t2 = m.teams
                assert s.team_wins(t1) == s.team_wins(t2)
                assert s.team_losses(t1) == s.team_losses(t2)
                assert t1 not in s.team_past_opponents(t2)
                required_format = (
                    "Bo3" if (s.team_wins(t1) == 2 or s.team_losses(t1) == 2) else "Bo1"
                )
                assert m.match_format == required_format
                m.winner = rng.choice(m.teams)

        assert s.is_finished()
        assert len(s.qualified_teams) == 8
        assert len(s.eliminated_teams) == 8


def test_swiss_determine_match_pairs_invalid():
    teams = make_teams(16)
    s = Swiss("Stage 1", teams)
    with pytest.raises(RoundError, match="number parameter is invalid"):
        _determine_match_pairs(s, 6, teams, 0)


def test_swiss_buchholz_override_r3_backtracking():
    teams = make_teams(16)
    s = Swiss("Stage 1", teams)
    apply_winners(s, {9, 2, 3, 4, 5, 6, 7, 8})
    apply_winners(s, {2, 8, 4, 6, 1, 15, 11, 13})

    r3 = generate_next_round(s)
    r3_required_matchups = [
        (2, 8),
        (4, 6),
        (3, 15),
        (5, 11),
        (7, 1),
        (9, 13),
        (10, 16),
        (12, 14),
    ]

    r3_actual_matchups = [(m.teams[0].id, m.teams[1].id) for m in r3.matches]
    assert r3_actual_matchups == r3_required_matchups


def test_swiss_rank_qualified_teams_unfinished():
    teams = make_teams(16)
    s = Swiss("Stage 1", teams)
    for _ in range(4):
        add_finished_round(s, generate_next_round(s))
    r5 = generate_next_round(s)
    s.add_round(r5)
    for m in r5.matches[:-1]:
        m.winner = m.teams[0]
    with pytest.raises(RuntimeError, match="stage is not finished"):
        rank_qualified_teams(s)


def test_swiss_rank_qualified_teams_elaborate():
    teams = make_teams(16)
    s = Swiss("Stage 1", teams)

    apply_winners(s, {2, 4, 6, 8, 9, 11, 13, 15})
    apply_winners(s, {1, 3, 4, 8, 10, 11, 12, 15})
    apply_winners(s, {1, 3, 5, 7, 8, 9, 12, 15})
    apply_winners(s, {2, 3, 6, 9, 10, 11})
    apply_winners(s, {1, 4, 12})
    assert s.is_finished()

    qualified_teams = rank_qualified_teams(s)
    qualified_team_ids = [team.id for team in qualified_teams]
    assert qualified_team_ids == [8, 15, 11, 9, 3, 4, 1, 12]
