"""
Swiss and Playoffs logic for classes Swiss and Playoffs in the tournament.
"""

from cs_major_sim.errors import RoundError
from cs_major_sim.models import Base, Match, Playoffs, Round, Swiss, Team

PRIORITY_MATCHES_TABLE = (
    ((1, 6), (2, 5), (3, 4)),
    ((1, 6), (2, 4), (3, 5)),
    ((1, 5), (2, 6), (3, 4)),
    ((1, 5), (2, 4), (3, 6)),
    ((1, 4), (2, 6), (3, 5)),
    ((1, 4), (2, 5), (3, 6)),
    ((1, 6), (2, 3), (4, 5)),
    ((1, 5), (2, 3), (4, 6)),
    ((1, 3), (2, 6), (4, 5)),
    ((1, 3), (2, 5), (4, 6)),
    ((1, 4), (2, 3), (5, 6)),
    ((1, 3), (2, 4), (5, 6)),
    ((1, 2), (3, 6), (4, 5)),
    ((1, 2), (3, 5), (4, 6)),
    ((1, 2), (3, 4), (5, 6)),
)

QUARTERFINALS_MATCHES_TABLE = ((1, 8), (4, 5), (2, 7), (3, 6))


def _sort_by_buchholz(stage: Swiss, teams: list[Team]) -> list[Team]:
    return sorted(
        teams,
        key=lambda t: sum(
            stage.team_wins(op) - stage.team_losses(op)
            for op in stage.team_past_opponents(t)
        ),
        reverse=True,
    )


def rank_qualified_teams(stage: Swiss) -> list[Team]:
    if not stage.is_finished():
        raise RuntimeError("The stage is not finished.")

    qualified_teams = list(stage.qualified_teams)

    qualified_teams.sort(key=lambda t: stage.team_initial_seed(t))
    qualified_teams = _sort_by_buchholz(stage, qualified_teams)
    qualified_teams.sort(key=lambda t: stage.team_losses(t))

    return qualified_teams


def generate_next_round(stage: Base) -> Round:
    if isinstance(stage, Swiss):
        return _swiss_next_round(stage)
    elif isinstance(stage, Playoffs):
        return _playoffs_next_round(stage)
    raise TypeError(f"Unsupported stage type: {type(stage).__name__}")


def _swiss_next_round(stage: Swiss) -> Round:
    if stage.is_finished():
        raise RuntimeError("The stage is already finished.")
    if stage.rounds and not stage.rounds[-1].is_finished():
        raise RoundError("The previous round is not complete.")
    round_number: int = len(stage.rounds) + 1
    round_matchups: list[Match] = _create_swiss_matchups(stage, round_number)
    return Round(round_number, round_matchups)


def _create_swiss_matchups(stage: Swiss, round_number: int) -> list[Match]:
    active_teams: list[Team] = list(stage.active_teams)
    active_teams.sort(key=lambda t: stage.team_initial_seed(t))
    active_teams = _sort_by_buchholz(stage, active_teams)
    pools: list[int] = sorted({stage.team_wins(t) for t in active_teams}, reverse=True)
    round_matchups: list[Match] = []
    for num_wins in pools:
        same_score_teams: list[Team] = [
            t for t in active_teams if stage.team_wins(t) == num_wins
        ]
        round_matchups += _determine_match_pairs(
            stage, round_number, same_score_teams, num_wins
        )
    return round_matchups


def _determine_match_pairs(
    stage: Swiss, round_number: int, teams: list[Team], num_wins: int
) -> list[Match]:
    num_matches: int = len(teams) // 2
    match_pairs: list[Match] = []
    if round_number == 1:
        match_pairs = [
            Match("Bo1", [t1, t2])
            for t1, t2 in zip(teams[:num_matches], teams[num_matches:])
        ]
    elif round_number == 2:
        match_pairs = [
            Match("Bo1", [t1, t2])
            for t1, t2 in zip(teams[:num_matches], reversed(teams[num_matches:]))
        ]
    elif round_number == 3:
        if num_wins == 1:
            if not _r3_mid_match_creation(stage, teams, "Bo1", match_pairs):
                raise RuntimeError("No match pairs were created.")
        else:
            match_pairs = [
                Match("Bo3", [t1, t2])
                for t1, t2 in zip(teams[:num_matches], reversed(teams[num_matches:]))
            ]
    elif round_number in (4, 5):
        match_pairs = _r4_r5_match_creation(stage, teams, "Bo3")
    else:
        raise RoundError("Round number parameter is invalid.")
    return match_pairs


def _r3_mid_match_creation(
    stage: Swiss, teams: list[Team], match_format: str, accumulated_matches: list[Match]
) -> bool:
    if len(teams) == 0:
        return True
    opponent_candidates = teams[1:]
    for op in reversed(opponent_candidates):
        if op in stage.team_past_opponents(teams[0]):
            continue
        updated_teams = [t for t in opponent_candidates if t != op]
        accumulated_matches.append(Match(match_format, [teams[0], op]))
        match_accepted: bool = _r3_mid_match_creation(
            stage, updated_teams, match_format, accumulated_matches
        )
        if match_accepted:
            return True
        accumulated_matches.pop()
    return False


def _r4_r5_match_creation(
    stage: Swiss, teams: list[Team], match_format: str
) -> list[Match]:
    for setup in PRIORITY_MATCHES_TABLE:
        if all(
            teams[rank1 - 1] not in stage.team_past_opponents(teams[rank2 - 1])
            for rank1, rank2 in setup
        ):
            return [
                Match(match_format, [teams[rank1 - 1], teams[rank2 - 1]])
                for rank1, rank2 in setup
            ]
    raise RuntimeError("All predetermined match setups failed.")


def _playoffs_next_round(stage: Playoffs) -> Round:
    if stage.is_finished():
        raise RuntimeError("The stage is already finished.")
    if stage.rounds and not stage.rounds[-1].is_finished():
        raise RoundError("The previous round is not complete.")
    round_number: int = len(stage.rounds) + 1
    round_matchups: list[Match] = _create_playoffs_matchups(stage, round_number)
    return Round(round_number, round_matchups)


def _create_playoffs_matchups(stage: Playoffs, round_number: int) -> list[Match]:
    if len(stage.rounds) != round_number - 1:
        raise RoundError("Round number parameter is invalid.")

    if round_number == 1:
        all_teams: list[Team] = list(stage.teams)
        all_teams.sort(key=lambda t: stage.team_initial_seed(t))
        round_matchups: list[Match] = [
            Match("Bo3", [all_teams[rank1 - 1], all_teams[rank2 - 1]])
            for rank1, rank2 in QUARTERFINALS_MATCHES_TABLE
        ]
        return round_matchups

    elif round_number in (2, 3):
        match_format: str = "Bo3" if round_number == 2 else "Bo5"
        previous_winners: list[Team] = []
        for m in stage.rounds[-1].matches:
            match_winner = m.winner
            if match_winner is not None:
                previous_winners.append(match_winner)
            else:
                raise RoundError("The previous round is not complete.")

        round_matchups: list[Match] = [
            Match(match_format, [previous_winners[i], previous_winners[i + 1]])
            for i in range(0, len(previous_winners), 2)
        ]
        return round_matchups

    else:
        raise RoundError("Round number parameter is invalid.")
