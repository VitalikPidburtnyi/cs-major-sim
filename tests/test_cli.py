import pytest

from cs_major_sim import cli


def populating_picks(
    target_location: tuple[int, int], picks: dict[cli.MatchKey, cli.Team]
) -> None:
    cursor = (0, 0)
    while cursor < target_location:
        cur_stage = cli.build_ongoing_stage(cursor, picks)
        cur_round = cli.build_ongoing_round(cur_stage)
        for m in cur_round.matches:
            picks[(*cursor, frozenset(m.teams))] = m.teams[0]
        cursor = cli.next_location(cursor)


def quick_set_first_time(
    cur_round: cli.Round, location: tuple[int, int], picks: dict[cli.MatchKey, cli.Team]
) -> bool:
    winner_changed = False
    for m in cur_round.matches:
        key = (*location, frozenset(m.teams))
        if key not in picks:
            picks[key] = m.teams[0]
            winner_changed = True
    return winner_changed


@pytest.mark.parametrize(
    "prev_loc, cur_loc, next_loc",
    [
        ((0, 0), (0, 1), (0, 2)),
        ((0, 2), (0, 3), (0, 4)),
        ((1, 1), (1, 2), (1, 3)),
        ((2, 2), (2, 3), (2, 4)),
        ((3, 0), (3, 1), (3, 2)),
        ((0, 4), (1, 0), (1, 1)),
        ((1, 3), (1, 4), (2, 0)),
        ((2, 4), (3, 0), (3, 1)),
    ],
)
def test_location_navigation(prev_loc, cur_loc, next_loc):
    assert cli.next_location(cur_loc) == next_loc
    assert cli.next_location(prev_loc) == cur_loc
    assert cli.prev_location(next_loc) == cur_loc
    assert cli.prev_location(cur_loc) == prev_loc


def test_tournament_boundaries(capsys):
    start_loc = (0, 0)
    end_loc = (3, 2)

    assert cli.prev_location(start_loc) == start_loc
    captured = capsys.readouterr().out
    assert "cannot move back" in captured
    assert cli.next_location(end_loc) == cli.CHAMPION_LOCATION


def test_fresh_tournament():
    cur_stage = cli.build_ongoing_stage((0, 0), {})
    assert cur_stage.name == "Stage 1"
    assert isinstance(cur_stage, cli.Swiss)
    assert len(cur_stage.rounds) == 0
    assert len(cur_stage.active_teams) == 16


def test_tournament_state():
    picks: dict[cli.MatchKey, cli.Team] = {}
    loc = (0, 1)
    populating_picks(cli.next_location(loc), picks)

    cur_stage = cli.build_ongoing_stage(loc, picks)
    assert len(cur_stage.rounds) == 1
    assert cur_stage.rounds[0].is_finished()

    cur_tournament = cli.build_partial_tournament(loc, picks)
    assert len(cur_tournament) == 1
    cur_stage = cur_tournament[-1]
    assert len(cur_stage.rounds) == 2
    assert cur_stage.rounds[0].is_finished()
    assert cur_stage.rounds[1].is_finished()

    populating_picks((1, 1), picks)
    new_tournament = cli.build_partial_tournament((1, 0), picks)
    assert len(new_tournament) == 2


@pytest.mark.parametrize(
    "loc, name, team_count, datatype",
    [
        ((1, 0), "Stage 2", 16, cli.Swiss),
        ((2, 0), "Stage 3", 16, cli.Swiss),
        ((3, 0), "Playoffs", 8, cli.Playoffs),
    ],
)
def test_stage_transition(loc, name, team_count, datatype):
    picks: dict[cli.MatchKey, cli.Team] = {}
    populating_picks(loc, picks)
    cur_stage = cli.build_ongoing_stage(loc, picks)
    assert cur_stage.name == name
    assert isinstance(cur_stage, datatype)
    assert len(cur_stage.rounds) == 0
    assert len(cur_stage.active_teams) == team_count


def test_change_match_winner():
    picks: dict[cli.MatchKey, cli.Team] = {}
    populating_picks((0, 2), picks)

    cur_stage = cli.build_partial_tournament((0, 1), picks)[-1]
    last_r1_match: cli.Match = cur_stage.rounds[0].matches[-1]

    r2_match_list: list[frozenset[cli.Team]] = [
        frozenset(m.teams) for m in cur_stage.rounds[1].matches
    ]
    first_r2_match_teams = cur_stage.rounds[1].matches[0].teams
    assert (
        picks[(0, 1, frozenset(first_r2_match_teams))]
        == picks[(0, 1, frozenset(reversed(first_r2_match_teams)))]
    )

    picks[(0, 0, frozenset(last_r1_match.teams))] = last_r1_match.teams[1]

    new_stage = cli.build_ongoing_stage((0, 1), picks)
    assert (
        cur_stage.rounds[0].matches[-1].winner != new_stage.rounds[0].matches[-1].winner
    )
    new_round = cli.build_ongoing_round(new_stage)

    old_pairings = [
        frozenset(m.teams)
        for m in new_round.matches
        if frozenset(m.teams) in r2_match_list
    ]
    new_pairings = [
        frozenset(m.teams)
        for m in new_round.matches
        if frozenset(m.teams) not in r2_match_list
    ]

    assert len(old_pairings) > 0
    assert len(new_pairings) > 0
    for old_pair in old_pairings:
        assert picks.get((0, 1, old_pair)) is not None
    for new_pair in new_pairings:
        assert picks.get((0, 1, new_pair)) is None

    new_tournament = cli.build_partial_tournament((0, 1), picks)
    for m in new_tournament[-1].rounds[1].matches:
        if frozenset(m.teams) in old_pairings:
            assert m.winner == picks[(0, 1, frozenset(m.teams))]
        else:
            assert m.winner is None


def test_pool_grouping(capsys):
    picks = {}
    populating_picks((0, 1), picks)
    cur_stage = cli.build_ongoing_stage((0, 1), picks)
    cur_round = cli.build_ongoing_round(cur_stage)
    cli.print_round_info(cur_stage, cur_round, (0, 1), picks)
    captured = capsys.readouterr().out
    assert "Stage 1. Round 2" in captured
    assert "1 wins / 0 losses" in captured
    assert "0 wins / 1 losses" in captured
    assert "MATCH WINNER" not in captured

    populating_picks((0, 2), picks)
    cli.print_round_info(cur_stage, cur_round, (0, 1), picks)

    captured = capsys.readouterr().out
    assert f"MATCH WINNER: {cur_round.matches[0].teams[0].name}." in captured


def test_playoff_headers(capsys):
    picks = {}
    populating_picks((3, 0), picks)
    cur_stage = cli.build_ongoing_stage((3, 0), picks)
    cur_round = cli.build_ongoing_round(cur_stage)
    cli.print_round_info(cur_stage, cur_round, (3, 0), picks)
    captured = capsys.readouterr().out
    assert "Quarterfinals." in captured
    assert "wins" not in captured
    assert "losses" not in captured

    invalid_round = cli.Round(4, cur_round.matches)
    with pytest.raises(cli.RoundError, match="number parameter is invalid"):
        cli.print_round_info(cur_stage, invalid_round, (3, 0), picks)


def test_select_winner(monkeypatch, capsys):
    picks = {}
    tested_input = iter(["a", "4", "0", "2"])
    monkeypatch.setattr("builtins.input", lambda _="": next(tested_input))

    cur_stage = cli.build_ongoing_stage((0, 0), picks)
    cur_round = cli.build_ongoing_round(cur_stage)

    tested_match = cur_round.matches[0]
    cli._select_winner(tested_match, (0, 0), picks)
    captured = capsys.readouterr().out

    assert picks[(0, 0, frozenset(tested_match.teams))] == tested_match.teams[1]
    assert "either 1 or 2" in captured
    assert "a valid integer" in captured


def test_cli_first_time(monkeypatch):
    picks = {}
    tested_input = iter(["1"] * 8)
    monkeypatch.setattr("builtins.input", lambda _="": next(tested_input))

    cur_stage = cli.build_ongoing_stage((0, 0), picks)
    cur_round = cli.build_ongoing_round(cur_stage)

    assert cli.set_first_time(cur_round, (0, 0), picks)
    for m in cur_round.matches:
        assert picks[(0, 0, frozenset(m.teams))] == m.teams[0]

    empty_iter = iter([])
    monkeypatch.setattr("builtins.input", lambda _="": next(empty_iter))
    assert not cli.set_first_time(cur_round, (0, 0), picks)

    for m in cur_round.matches[:2]:
        del picks[(0, 0, frozenset(m.teams))]

    other_iter = iter(["2", "2"])
    monkeypatch.setattr("builtins.input", lambda _="": next(other_iter))
    assert cli.set_first_time(cur_round, (0, 0), picks)

    for m in cur_round.matches[:2]:
        assert picks[(0, 0, frozenset(m.teams))] == m.teams[1]
    for m in cur_round.matches[2:]:
        assert picks[(0, 0, frozenset(m.teams))] == m.teams[0]


def test_change_winner(capsys, monkeypatch):
    picks = {}
    populating_picks((0, 1), picks)
    cur_stage = cli.build_ongoing_stage((0, 0), picks)
    cur_round = cli.build_ongoing_round(cur_stage)

    tested_input = iter(
        [
            "x",
            "1",
            "change",
            "a",
            "0",
            str(len(cur_round.matches) + 1),
            "1",
            "0",
            "2",
            "next",
        ]
    )
    monkeypatch.setattr("builtins.input", lambda _="": next(tested_input))

    cmd = cli.change_winner(cur_stage, cur_round, (0, 0), picks)
    assert cmd == "next"

    assert (
        picks[(0, 0, frozenset(cur_round.matches[0].teams))]
        == cur_round.matches[0].teams[1]
    )
    for m in cur_round.matches[1:]:
        assert picks[(0, 0, frozenset(m.teams))] == m.teams[0]

    captured = capsys.readouterr().out
    assert "Enter 'next', 'back', 'change' or 'quit'" in captured
    assert "Choose a match number between 1" in captured
    assert "Enter a valid integer" in captured
    assert "Choose a number that is either 1 or 2" in captured


def test_mini_loop(capsys, monkeypatch):
    first_match = cli.build_ongoing_round(cli.build_ongoing_stage((0, 0), {})).matches[
        0
    ]

    tested_input = iter(
        ["1"] * 8
        + ["back", "change", "1", "2", "next", "a", "3"]
        + ["1"] * 8
        + ["back", "quit"]
    )
    monkeypatch.setattr("builtins.input", lambda _="": next(tested_input))

    cli.run_cli()
    captured = capsys.readouterr().out

    assert "You cannot move back" in captured
    assert "Choose a number that is either 1 or 2" in captured

    r1_pos = captured.index("Stage 1. Round 1")
    r2_pos = captured.index("Stage 1. Round 2")
    m1_pos = captured.index(f"MATCH WINNER: {first_match.teams[0].name}")
    m2_pos = captured.index(f"MATCH WINNER: {first_match.teams[1].name}")

    assert r1_pos < m1_pos < m2_pos < r2_pos
    assert (
        r2_pos
        < captured.rindex("Stage 1. Round 1")
        < captured.rindex(f"MATCH WINNER: {first_match.teams[1].name}")
    )


def test_full_simulation(capsys, monkeypatch):
    tested_input = iter(["next"] * 18 + ["quit"])
    monkeypatch.setattr("builtins.input", lambda _="": next(tested_input))
    monkeypatch.setattr(cli, "set_first_time", quick_set_first_time)

    cli.run_cli()

    captured = capsys.readouterr().out

    s1_pos = captured.index("Stage 1")
    s2_pos = captured.index("Stage 2")
    s3_pos = captured.index("Stage 3")
    quarter_pos = captured.index("Quarterfinals")
    semi_pos = captured.index("Semifinals")
    grand_pos = captured.index("Grand Final")
    champion_pos = captured.index("PGL Major Singapore 2026 champion is")

    assert s1_pos < s2_pos < s3_pos < quarter_pos < semi_pos < grand_pos < champion_pos
