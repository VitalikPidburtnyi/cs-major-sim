"""
Command-line interface program simulating PGL Major Singapore 2026.
"""

from cs_major_sim.brackets import generate_next_round, rank_qualified_teams
from cs_major_sim.data import STAGE_1_INVITES, STAGE_2_INVITES, STAGE_3_INVITES
from cs_major_sim.errors import RoundError
from cs_major_sim.models import Base, Match, Playoffs, Round, Swiss, Team

STAGE_NAME_DICT = {0: "Stage 1", 1: "Stage 2", 2: "Stage 3", 3: "Playoffs"}
PLAYOFF_ROUND_NAME_DICT = {1: "Quarterfinals.", 2: "Semifinals.", 3: "Grand Final."}

MAX_ROUNDS_DICT = {0: 5, 1: 5, 2: 5, 3: 3}
CHAMPION_LOCATION = (4, 0)

BIG_BANNER = "=" * 45
SMALL_BANNER = "=" * 12


def print_round_info(
    cur_stage: Base,
    cur_round: Round,
    location: tuple[int, int],
    picks: dict[tuple[int, int, int], int],
) -> None:

    prior_rounds = cur_stage.rounds[: cur_round.round_number - 1]
    team_wins_dict: dict[Team, int] = {
        t: sum(t == m.winner for r in prior_rounds for m in r.matches)
        for t in cur_round.teams
    }
    team_losses_dict: dict[Team, int] = {
        t: sum(t == m.loser for r in prior_rounds for m in r.matches)
        for t in cur_round.teams
    }

    pools: set[tuple[int, int]] = {
        (team_wins_dict[t], team_losses_dict[t]) for t in cur_round.teams
    }
    pool_matches: dict[tuple[int, int], list[tuple[int, Match]]] = {
        pool: [
            (i, m)
            for i, m in enumerate(cur_round.matches)
            if (team_wins_dict[m.teams[0]], team_losses_dict[m.teams[0]]) == pool
        ]
        for pool in pools
    }

    if isinstance(cur_stage, Swiss):
        round_str = f"Round {cur_round.round_number}."
    elif isinstance(cur_stage, Playoffs):
        if cur_round.round_number not in PLAYOFF_ROUND_NAME_DICT:
            raise RoundError("Round number parameter is invalid.")
        round_str = PLAYOFF_ROUND_NAME_DICT[cur_round.round_number]
    else:
        raise TypeError(f"Unsupported stage type: {type(cur_stage).__name__}")

    print(f"\n{BIG_BANNER}\nPGL Major Singapore 2026.\n{cur_stage.name}. {round_str}")
    for wins, losses in sorted(pools, reverse=True):
        if isinstance(cur_stage, Swiss):
            print(f"\n{SMALL_BANNER} {wins} wins / {losses} losses {SMALL_BANNER}")

        for i, m in pool_matches[(wins, losses)]:
            winner_str = ""
            pick_key = picks.get((location[0], location[1], i))
            if pick_key is not None:
                winner_str = f" MATCH WINNER: {m.teams[pick_key].name}."
            print(f"Match {i + 1}: {m}{winner_str}")
    print(f"{BIG_BANNER}\n")


def set_first_time(
    cur_round: Round, location: tuple[int, int], picks: dict[tuple[int, int, int], int]
) -> bool:
    winner_changed = False
    for key in range(len(cur_round.matches)):
        if picks.get((location[0], location[1], key)) is None:
            _select_winner(key, cur_round, location, picks)
            winner_changed = True
    return winner_changed


def change_winner(
    cur_stage: Base,
    cur_round: Round,
    location: tuple[int, int],
    picks: dict[tuple[int, int, int], int],
) -> str:
    prompt = (
        "Type 'next' if you want to move to the next round;\n"
        "'back' if you want to move to the previous round;\n"
        "'change' if you want to change a match winner in this round;\n"
        "'quit' if you want to quit the major simulation. >> "
    )

    while True:
        user_input = input(prompt).strip().lower()
        if user_input in ("next", "back", "quit"):
            break
        elif user_input != "change":
            print("Invalid input. Enter 'next', 'back', 'change' or 'quit'.")
            continue

        while True:
            try:
                key = (
                    int(
                        input(
                            "Choose a match number to select a different winner. >> "
                        ).strip()
                    )
                    - 1
                )
                if key in range(len(cur_round.matches)):
                    break
                print(
                    f"Invalid input. Choose a number between 1 and {len(cur_round.matches)}."
                )
            except ValueError:
                print("Invalid input. Enter a valid integer.")

        if _select_winner(key, cur_round, location, picks):
            for k in list(picks):
                if (k[0], k[1]) > location:
                    del picks[k]

        print_round_info(cur_stage, cur_round, location, picks)
    return user_input


def _select_winner(
    key: int,
    cur_round: Round,
    location: tuple[int, int],
    picks: dict[tuple[int, int, int], int],
) -> bool:
    prompt = (
        f"Choose a winner of match {key + 1}: {cur_round.matches[key]} "
        f"Select 1 for {cur_round.matches[key].teams[0].name}, "
        f"2 for {cur_round.matches[key].teams[1].name}. >> "
    )

    while True:
        try:
            pick = int(input(prompt).strip())
            if pick in (1, 2):
                break
            else:
                print("Invalid input. Choose a number that is either 1 or 2.")
        except ValueError:
            print("Invalid input. Enter a valid integer.")

    pick_index = pick - 1
    winner_changed = picks.get((location[0], location[1], key)) != pick_index
    picks[location[0], location[1], key] = pick_index
    return winner_changed


def _build_stages(
    location: tuple[int, int],
    picks: dict[tuple[int, int, int], int],
    include_last_round: bool,
) -> list[Base]:
    cur_stage: Base | None = None
    cur_stages: list[Base] = []

    for stage_num in range(location[0] + 1):
        if stage_num == 0:
            cur_stage = Swiss(STAGE_NAME_DICT[stage_num], STAGE_1_INVITES)
        elif stage_num == 1:
            assert isinstance(cur_stage, Swiss)
            cur_stage = Swiss(
                STAGE_NAME_DICT[stage_num],
                STAGE_2_INVITES + rank_qualified_teams(cur_stage),
            )
        elif stage_num == 2:
            assert isinstance(cur_stage, Swiss)
            cur_stage = Swiss(
                STAGE_NAME_DICT[stage_num],
                STAGE_3_INVITES + rank_qualified_teams(cur_stage),
            )
        elif stage_num == 3:
            assert isinstance(cur_stage, Swiss)
            cur_stage = Playoffs(
                STAGE_NAME_DICT[stage_num], rank_qualified_teams(cur_stage)
            )
        else:
            raise ValueError("Stage number is invalid.")

        if stage_num < location[0]:
            rounds_played = MAX_ROUNDS_DICT[stage_num]
        elif include_last_round:
            rounds_played = location[1] + 1
        else:
            rounds_played = location[1]

        assert cur_stage is not None
        for round_num in range(rounds_played):
            r = generate_next_round(cur_stage)
            cur_stage.add_round(r)
            for i, m in enumerate(r.matches):
                pick = picks.get((stage_num, round_num, i))
                if pick is not None:
                    m.winner = m.teams[pick]

        cur_stages.append(cur_stage)

    return cur_stages


def build_ongoing_stage(
    location: tuple[int, int], picks: dict[tuple[int, int, int], int]
) -> Base:
    return _build_stages(location, picks, False)[-1]


def build_ongoing_round(cur_stage: Base) -> Round:
    cur_round = generate_next_round(cur_stage)
    cur_stage.add_round(cur_round)
    return cur_round


def build_partial_tournament(
    location: tuple[int, int], picks: dict[tuple[int, int, int], int]
) -> list[Base]:
    return _build_stages(location, picks, True)


def next_location(location: tuple[int, int]) -> tuple[int, int]:
    if location[1] == MAX_ROUNDS_DICT[location[0]] - 1:
        location = (location[0] + 1, 0)
    else:
        location = (location[0], location[1] + 1)
    return location


def prev_location(location: tuple[int, int]) -> tuple[int, int]:
    if location == (0, 0):
        print("Stage 1, Round 1 is the first round in the tournament.")
    elif location[1] == 0:
        location = (location[0] - 1, MAX_ROUNDS_DICT[location[0] - 1] - 1)
    else:
        location = (location[0], location[1] - 1)
    return location


def champion_announcement(
    location: tuple[int, int], picks: dict[tuple[int, int, int], int]
) -> str:
    major_winner = (
        build_partial_tournament(location, picks)[-1].rounds[-1].matches[0].winner
    )
    assert major_winner is not None

    print(
        f"\n{BIG_BANNER}\nPGL Major Singapore 2026 champion is {major_winner.name}!\n{BIG_BANNER}\n"
    )
    user_input = (
        input(
            "The tournament is over. Enter 'back' to go to the previous round, or 'quit' to exit. >> "
        )
        .strip()
        .lower()
    )
    while user_input not in ("back", "quit"):
        user_input = input("Invalid input. Enter 'back' or 'quit'. >> ").strip().lower()

    return user_input


def run_cli() -> None:
    location: tuple[int, int] = (0, 0)
    picks: dict[tuple[int, int, int], int] = {}

    while True:
        if location == CHAMPION_LOCATION:
            location = prev_location(location)

            further_action = champion_announcement(location, picks)
            if further_action == "quit":
                break

        cur_stage = build_ongoing_stage(location, picks)
        cur_round = build_ongoing_round(cur_stage)

        print_round_info(cur_stage, cur_round, location, picks)
        if set_first_time(cur_round, location, picks):
            print_round_info(cur_stage, cur_round, location, picks)

        further_action = change_winner(cur_stage, cur_round, location, picks)

        if further_action == "next":
            location = next_location(location)
        elif further_action == "back":
            location = prev_location(location)
        else:
            break


if __name__ == "__main__":
    run_cli()
