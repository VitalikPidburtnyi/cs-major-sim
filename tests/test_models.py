from dataclasses import FrozenInstanceError

import pytest

from cs_major_sim.errors import MatchError, RoundError, TeamError
from cs_major_sim.models import Match, Playoffs, Round, Swiss, Team

TEAM_A = Team("Team Vitality", "VITA", 1)
TEAM_B = Team("Team Liquid", "TL", 2)
TEAM_C = Team("Astralis", "AST", 3)
TEAM_D = Team("FaZe Clan", "FAZE", 4)
TEAM_E = Team("G2 Esports", "G2", 5)


@pytest.fixture
def match_ab():
    return make_match(TEAM_A, TEAM_B)


@pytest.fixture
def match_cd():
    return make_match(TEAM_C, TEAM_D)


def make_match(t1: Team, t2: Team, match_format: str = "Bo1"):
    return Match(match_format, [t1, t2])


def make_teams(team_count: int):
    return [Team("", "", i) for i in range(1, team_count + 1)]


def create_match_pairs(teams: list[Team]) -> list[Match]:
    return [make_match(teams[i], teams[i + 1]) for i in range(0, len(teams), 2)]


def test_team_immutability():
    team = Team("Natus Vincere", "NAVI", 100)
    with pytest.raises(FrozenInstanceError):
        team.name = "Astralis"


def test_team_equality():
    team1 = Team("Natus Vincere", "NAVI", 100)
    team2 = Team("Natus Vincere", "NAVI", 50)
    team3 = Team("Navi", "N", 100)
    assert team1 != team2
    assert team1 == team3


def test_team_hashability():
    team1 = Team("Natus Vincere", "NAVI", 100)
    team2 = Team("Natus Vincere", "NAVI", 50)
    team3 = Team("Navi", "NATUS", 100)
    assert len({team1, team2}) == 2
    assert len({team1, team3}) == 1


@pytest.mark.parametrize("match_format", ["", "aaa", "111", "bo1", "bo3", "bo5"])
def test_match_invalid_match_format(match_format):
    with pytest.raises(MatchError, match="format is invalid"):
        Match(match_format, [TEAM_A, TEAM_B])


@pytest.mark.parametrize("match_format", ["Bo1", "Bo3", "Bo5"])
def test_match_correct_match_format(match_format):
    assert Match(match_format, [TEAM_A, TEAM_B]).match_format == match_format


@pytest.mark.parametrize("teams", [[], [TEAM_A], [TEAM_A, TEAM_B, TEAM_C]])
def test_match_invalid_team_count(teams):
    with pytest.raises(TeamError, match="exactly 2 teams"):
        Match("Bo1", teams)


@pytest.mark.parametrize(
    "attr, value",
    [("teams", [TEAM_A, TEAM_B]), ("loser", TEAM_B), ("match_format", "Bo1")],
)
def test_match_invalid_attribute_assignment(match_ab, attr, value):
    with pytest.raises(AttributeError):
        setattr(match_ab, attr, value)


def test_match_same_team_twice():
    with pytest.raises(TeamError, match="must be different"):
        Match("Bo1", [TEAM_A, TEAM_A])

    team1 = Team("Natus Vincere", "NAVI", 100)
    team2 = Team("Navi", "N", 100)
    with pytest.raises(TeamError, match="must be different"):
        Match("Bo1", [team1, team2])


def test_match_winner_other_team(match_ab):
    with pytest.raises(TeamError, match="does not play"):
        match_ab.winner = TEAM_C


def test_match_winner_already_set(match_ab):
    match_ab.winner = TEAM_A
    with pytest.raises(RuntimeError, match="already set"):
        match_ab.winner = TEAM_B


def test_match_is_finished(match_ab):
    assert not match_ab.is_finished()
    match_ab.winner = TEAM_A
    assert match_ab.is_finished()


def test_match_has_team(match_ab):
    assert match_ab.has_team(TEAM_A)
    assert match_ab.has_team(TEAM_B)
    assert not match_ab.has_team(TEAM_C)


def test_match_home_winner(match_ab):
    assert match_ab.winner is None
    assert match_ab.loser is None

    match_ab.winner = TEAM_A
    assert match_ab.winner == TEAM_A
    assert match_ab.loser == TEAM_B


def test_match_away_winner(match_ab):
    match_ab.winner = TEAM_B
    assert match_ab.winner == TEAM_B
    assert match_ab.loser == TEAM_A


def test_match_returns_correct_teams():
    teams = [TEAM_A, TEAM_B]
    match = Match("Bo1", teams)
    assert match.teams == tuple(teams)


def test_match_accepts_teams_tuple():
    teams = (TEAM_A, TEAM_B)
    match = Match("Bo1", teams)
    assert match.teams == teams


def test_match_teams_do_not_change():
    teams = [TEAM_A, TEAM_B]
    match = Match("Bo1", teams)
    teams.append(TEAM_C)
    assert match.teams == (TEAM_A, TEAM_B)


@pytest.mark.parametrize("round_number", [-1, 0, 6])
def test_round_invalid_round_number(match_ab, match_cd, round_number):
    with pytest.raises(RoundError, match="must be between"):
        Round(round_number, [match_ab, match_cd])


@pytest.mark.parametrize("round_number", [1, 2, 3, 4, 5])
def test_round_correct_round_number(match_ab, match_cd, round_number):
    r = Round(round_number, [match_ab, match_cd])
    assert r.round_number == round_number


@pytest.mark.parametrize(
    "attr, value",
    [
        ("teams", [TEAM_A, TEAM_B]),
        ("matches", (make_match(TEAM_A, TEAM_B),)),
        ("round_number", 1),
    ],
)
def test_round_invalid_attribute_assignment(match_ab, attr, value):
    with pytest.raises(AttributeError):
        setattr(Round(1, [match_ab]), attr, value)


def test_round_invalid_team_repetition(match_ab):
    with pytest.raises(TeamError, match="one match"):
        Round(1, [match_ab, make_match(TEAM_A, TEAM_C)])


def test_round_accepts_matches_tuple(match_ab, match_cd):
    matches = (match_ab, match_cd)
    r = Round(1, matches)
    assert r.matches == matches


def test_round_matches_do_not_change(match_ab, match_cd):
    matches = [match_ab]
    r = Round(1, matches)
    matches.append(match_cd)
    assert r.matches == (match_ab,)


def test_round_no_matches():
    with pytest.raises(RoundError, match="at least one match"):
        Round(1, [])


def test_round_is_finished(match_ab, match_cd):
    r = Round(1, [match_ab, match_cd])
    assert not r.is_finished()

    match_ab.winner = TEAM_A
    assert not r.is_finished()
    match_cd.winner = TEAM_C
    assert r.is_finished()


def test_round_find_match(match_ab, match_cd):
    r = Round(1, [match_ab, match_cd])
    assert r.find_match(TEAM_A) == match_ab
    assert r.find_match(TEAM_C) == match_cd
    assert r.find_match(TEAM_E) is None


def test_round_contains_team(match_ab):
    r = Round(1, [match_ab])
    assert r.contains_team(TEAM_A)
    assert r.contains_team(TEAM_B)
    assert not r.contains_team(TEAM_C)


def test_round_returns_team_set(match_ab, match_cd):
    r1 = Round(1, [match_ab])
    assert r1.teams == {TEAM_A, TEAM_B}

    r2 = Round(1, [match_ab, match_cd])
    assert r2.teams == {TEAM_A, TEAM_B, TEAM_C, TEAM_D}


@pytest.mark.parametrize("team_count", [0, 8, 15, 17, 24])
def test_swiss_wrong_number_teams(team_count):
    with pytest.raises(TeamError, match="must receive exactly"):
        Swiss("Stage 1", make_teams(team_count))


@pytest.mark.parametrize(
    "attr, value",
    [
        ("name", "Stage 1"),
        ("rounds", Round(1, create_match_pairs(make_teams(16)))),
        ("teams", make_teams(16)),
        ("active_teams", make_teams(16)),
        ("qualified_teams", make_teams(8)),
        ("eliminated_teams", make_teams(8)),
    ],
)
def test_swiss_invalid_attribute_assignment(attr, value):
    with pytest.raises(AttributeError):
        setattr(Swiss("Stage 1", make_teams(16)), attr, value)


def test_swiss_team_listed_twice():
    with pytest.raises(TeamError, match="must be listed"):
        Swiss("Stage 1", [*make_teams(15), TEAM_A])


def test_swiss_incomplete_round():
    teams = make_teams(16)
    s = Swiss("Stage 1", teams)

    r1_matches = create_match_pairs(teams)
    r1 = Round(1, r1_matches)
    s.add_round(r1)
    for m in r1.matches[:-1]:
        m.winner = m.teams[0]

    r2_matches = create_match_pairs(sorted(s.active_teams, key=lambda team: team.id))
    r2 = Round(2, r2_matches)

    with pytest.raises(RuntimeError, match="previous round is not"):
        s.add_round(r2)


def test_swiss_invalid_round_number():
    teams = make_teams(16)
    s = Swiss("Stage 1", teams)

    r1_matches = create_match_pairs(teams)

    with pytest.raises(RoundError, match="round number does not"):
        s.add_round(Round(2, r1_matches))

    r1 = Round(1, r1_matches)
    s.add_round(r1)
    for m in r1.matches:
        m.winner = m.teams[0]

    r2_matches = create_match_pairs(sorted(s.active_teams, key=lambda team: team.id))
    r2 = Round(3, r2_matches)

    with pytest.raises(RoundError, match="round number does not"):
        s.add_round(r2)


def test_swiss_invalid_round_teams():
    teams = make_teams(16)
    s = Swiss("Stage 1", teams)

    r1_matches = create_match_pairs(teams)
    r1 = Round(1, r1_matches)
    s.add_round(r1)
    for m in r1.matches:
        m.winner = m.teams[0]

    r2 = Round(2, create_match_pairs([*teams[:-1], Team("", "", 100)]))
    with pytest.raises(TeamError, match="round teams do not"):
        s.add_round(r2)


def test_swiss_already_finished():
    teams = make_teams(16)
    s = Swiss("Stage 1", teams)
    for round_number in range(1, 6):
        teams_by_id = sorted(s.active_teams, key=lambda team: team.id)
        teams_by_wins = sorted(teams_by_id, key=lambda team: s.team_wins(team))
        r = Round(round_number, create_match_pairs(teams_by_wins))
        s.add_round(r)
        for m in r.matches:
            m.winner = m.teams[0]
    assert s.is_finished()
    with pytest.raises(RuntimeError, match="already finished"):
        s.add_round(Round(1, [make_match(teams[0], teams[1])]))


def test_swiss_initialization_parameters():
    teams = make_teams(16)
    name = "Stage 1"
    s = Swiss(name, teams)
    assert s.name == name
    assert s.teams == set(teams)
    assert s.rounds == ()
    assert s.active_teams == set(teams)
    assert s.qualified_teams == set()
    assert s.eliminated_teams == set()
    assert not s.is_finished()


def test_swiss_teams_do_not_change():
    teams = make_teams(16)
    expected_teams = set(teams)
    s = Swiss("Stage 1", teams)
    teams.append(Team("", "", 17))
    assert s.teams == expected_teams

    s.teams.add(Team("", "", 17))
    assert s.teams == expected_teams


def test_swiss_team_initial_seed():
    teams = list(reversed(make_teams(16)))
    s = Swiss("Stage 1", teams)
    for seed, team in enumerate(teams, start=1):
        assert seed == s.team_initial_seed(team)


@pytest.mark.parametrize(
    "swiss_method",
    [
        Swiss.team_initial_seed,
        Swiss.team_wins,
        Swiss.team_losses,
        Swiss.team_past_opponents,
    ],
)
def test_swiss_unknown_team(swiss_method):
    s = Swiss("Stage 1", make_teams(16))
    with pytest.raises(TeamError, match="team is not present"):
        swiss_method(s, Team("", "", 17))


def test_swiss_mid_round_records():
    teams = make_teams(16)
    s = Swiss("Stage 1", teams)
    r1 = Round(1, create_match_pairs(teams))
    s.add_round(r1)
    selected_match = r1.matches[0]
    winning_team, losing_team = selected_match.teams
    selected_match.winner = winning_team

    assert s.team_wins(winning_team) == 1
    assert s.team_losses(winning_team) == 0
    assert s.team_wins(losing_team) == 0
    assert s.team_losses(losing_team) == 1
    assert s.team_past_opponents(winning_team) == {losing_team}
    assert s.team_past_opponents(losing_team) == {winning_team}

    assert s.team_wins(r1.matches[1].teams[0]) == 0
    assert s.team_wins(r1.matches[1].teams[1]) == 0
    assert s.team_losses(r1.matches[1].teams[0]) == 0
    assert s.team_losses(r1.matches[1].teams[1]) == 0
    assert s.team_past_opponents(r1.matches[1].teams[0]) == set()
    assert s.team_past_opponents(r1.matches[1].teams[1]) == set()

    assert not s.is_finished()
    assert s.active_teams == set(teams)


def test_swiss_full_simulation():
    test_setups = {
        1: (8, 0, 0, 16, False),
        2: (8, 0, 0, 16, False),
        3: (8, 2, 2, 12, False),
        4: (6, 5, 5, 6, False),
        5: (3, 8, 8, 0, True),
    }
    teams = make_teams(16)
    s = Swiss("Stage 1", teams)
    for round_number in range(1, 6):
        teams_by_id = sorted(s.active_teams, key=lambda team: team.id)
        teams_by_wins = sorted(teams_by_id, key=lambda team: s.team_wins(team))
        r = Round(round_number, create_match_pairs(teams_by_wins))
        s.add_round(r)
        for m in r.matches:
            m.winner = m.teams[0]

        assert len(r.matches) == test_setups[round_number][0]
        assert len(s.qualified_teams) == test_setups[round_number][1]
        assert len(s.eliminated_teams) == test_setups[round_number][2]
        assert len(s.active_teams) == test_setups[round_number][3]
        assert s.is_finished() == test_setups[round_number][4]

    assert all(s.team_wins(team) == 3 for team in s.qualified_teams)
    assert all(s.team_losses(team) == 3 for team in s.eliminated_teams)
    assert s.qualified_teams.isdisjoint(s.eliminated_teams)
    assert s.qualified_teams.union(s.eliminated_teams) == s.teams

    assert s.team_past_opponents(teams[0]) == {teams[1], teams[2], teams[4]}
    assert s.team_wins(teams[0]) == 3
    assert s.team_losses(teams[0]) == 0

    assert s.team_past_opponents(teams[2]) == {teams[0], teams[1], teams[3], teams[4]}
    assert s.team_wins(teams[2]) == 3
    assert s.team_losses(teams[2]) == 2


@pytest.mark.parametrize("team_count", [0, 4, 7, 9, 16])
def test_playoffs_wrong_number_teams(team_count):
    with pytest.raises(TeamError, match="must receive exactly"):
        Playoffs("Playoffs", make_teams(team_count))


def test_playoffs_other_team():
    teams = make_teams(8)
    p = Playoffs("Playoffs", teams)
    with pytest.raises(TeamError, match="team is not present"):
        p.is_eliminated(Team("", "", 9))


def test_playoffs_invalid_attribute_assignment():
    with pytest.raises(AttributeError):
        Playoffs("Playoffs", make_teams(8)).champion = TEAM_A


def test_playoffs_full_simulation():
    teams = make_teams(8)
    p = Playoffs("Playoffs", teams)

    matches = create_match_pairs(teams)
    r1 = Round(1, matches)
    p.add_round(r1)
    for m in r1.matches:
        m.winner = m.teams[0]
        assert p.is_eliminated(m.teams[1])
    assert not p.is_finished()
    assert p.champion is None
    assert p.active_teams == set(teams[::2])

    matches = create_match_pairs(sorted(p.active_teams, key=lambda team: team.id))
    r2 = Round(2, matches)
    p.add_round(r2)
    for m in r2.matches:
        m.winner = m.teams[0]
        assert p.is_eliminated(m.teams[1])
    assert not p.is_finished()
    assert p.champion is None
    assert p.active_teams == set(teams[::4])

    matches = create_match_pairs(sorted(p.active_teams, key=lambda team: team.id))
    r3 = Round(3, matches)
    p.add_round(r3)
    for m in r3.matches:
        m.winner = m.teams[0]
        assert p.is_eliminated(m.teams[1])
    champion = teams[0]
    assert p.is_finished()
    assert p.champion == champion
    assert p.active_teams == {champion}
    assert not p.is_eliminated(champion)

    r4 = Round(3, matches)
    with pytest.raises(RuntimeError, match="already finished"):
        p.add_round(r4)
