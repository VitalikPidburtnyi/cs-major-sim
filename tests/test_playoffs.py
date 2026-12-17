import pytest
import random
from cs_major_sim.brackets import generate_next_round, _create_playoffs_matchups
from cs_major_sim.models import Team, Round, Playoffs
from cs_major_sim.errors import RoundError

EXPECTED_MATCHUPS = [[(1, 8), (4, 5), (2, 7), (3, 6)],
                     [(1, 4), (2, 3)],
                     [(1, 2)]]
EXPECTED_FORMATS = [["Bo3"] * 4, ["Bo3"] * 2, ["Bo5"]]

def make_teams(team_count: int) -> list[Team]:
    return [Team(f"Team {i}", f"T{i}", i) for i in range(1, team_count + 1)]

def add_finished_round(p: Playoffs, r: Round) -> None:
    p.add_round(r)
    for m in r.matches:
        m.winner = m.teams[0]
    assert r.is_finished()

def apply_winners(p: Playoffs, winner_ids: set[int]):
    r = generate_next_round(p)
    p.add_round(r)
    for m in r.matches:
        m.winner = next(t for t in m.teams if t.id in winner_ids)
    assert r.is_finished()

def test_playoffs_previous_round_unfinished():
    teams = make_teams(8)
    p = Playoffs("Playoffs", teams)
    r1 = generate_next_round(p)
    p.add_round(r1)

    for m in r1.matches[:-1]:
        m.winner = m.teams[0]
    assert not r1.is_finished()

    with pytest.raises(RoundError, match="round is not complete"):
        generate_next_round(p)

    with pytest.raises(RoundError, match="round is not complete"):
        _create_playoffs_matchups(p, 2)

def test_playoffs_already_finished():
    teams = make_teams(8)
    p = Playoffs("Playoffs", teams)

    for i in range(3):
        add_finished_round(p, generate_next_round(p))
    assert p.is_finished()

    with pytest.raises(RuntimeError, match="is already finished"):
        generate_next_round(p)

@pytest.mark.parametrize("invalid_round", [0, 2, 4, 10])
def test_playoffs_create_matchups_invalid_round(invalid_round):
    teams = make_teams(8)
    p = Playoffs("Playoffs", teams)
    with pytest.raises(RoundError, match="number parameter is invalid"):
        _create_playoffs_matchups(p, invalid_round)

def test_playoffs_create_matchups_wrong_round():
    teams = make_teams(8)
    p = Playoffs("Playoffs", teams)
    for i in range(3):
        add_finished_round(p, generate_next_round(p))
    assert p.is_finished()

    with pytest.raises(RoundError, match="number parameter is invalid"):
        _create_playoffs_matchups(p, 3)

def test_playoffs_basic_bracket_cohesion():
    teams = make_teams(8)
    p = Playoffs("Playoffs", teams)

    for i in range(3):
        r = generate_next_round(p)
        actual_matchups = [(m.teams[0].id, m.teams[1].id) for m in r.matches]
        actual_formats = [m.match_format for m in r.matches]
        assert actual_matchups == EXPECTED_MATCHUPS[i]
        assert actual_formats == EXPECTED_FORMATS[i]
        add_finished_round(p, r)

    assert p.is_finished()
    assert p.champion == teams[0]

def test_playoffs_elaborate_bracket_cohesion():
    for rng_seed in range(5):
        rng = random.Random(rng_seed)
        teams = make_teams(8)
        p = Playoffs("Playoffs", teams)

        for i in range(3):
            r = generate_next_round(p)
            p.add_round(r)
            for m in r.matches:
                t1, t2 = m.teams
                assert p.team_wins(t1) == p.team_wins(t2)
                assert p.team_losses(t1) == 0
                assert p.team_losses(t2) == 0
                required_format = "Bo5" if r.round_number == 3 else "Bo3"
                assert m.match_format == required_format
                m.winner = rng.choice(m.teams)
        assert p.is_finished()

def test_playoffs_underdog_upset_logic():
    teams = make_teams(8)
    p = Playoffs("Playoffs", teams)
    apply_winners(p, {8, 4, 2, 3})
    apply_winners(p, {4, 3})
    apply_winners(p, {3})

    r2_required_matchups = [(8, 4), (2, 3)]
    r2_actual_matchups = [(m.teams[0].id, m.teams[1].id) for m in p.rounds[1].matches]
    assert r2_actual_matchups == r2_required_matchups

    assert p.is_finished()
    assert p.champion == teams[2]