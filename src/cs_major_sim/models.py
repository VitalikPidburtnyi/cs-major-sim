"""
Conceptual models for Team, Match, Round, Base, Swiss, Playoffs for the CS major.
"""

from abc import ABC, abstractmethod
from collections.abc import Sequence
from dataclasses import dataclass, field

from cs_major_sim.errors import MatchError, RoundError, TeamError


@dataclass(frozen=True)
class Team:
    """
    Class Team represents a single Team in the competition.
    Attributes:
        name: team's full name.
        tag: team's tag based on its name.
        id: team's unique id.
    """

    name: str = field(compare=False)
    tag: str = field(compare=False)
    id: int


class Match:
    """
    Class Match represents a single Match in the competition.
    """

    def __init__(self, match_format: str, teams: Sequence[Team]) -> None:
        """
        Initializes and validates input values.
        :param match_format: match format, Bo1, Bo3 or Bo5 (grand final only).
        :param teams: sequence containing two teams in a match.
        Raises:
            TeamError: if the match does not have exactly 2 teams.
            TeamError: if match has the same team entered twice.
            MatchError: if the entered match format is invalid.
        """

        if len(teams) != 2:
            raise TeamError("The match does not have exactly 2 teams.")
        if teams[0] == teams[1]:
            raise TeamError("Teams in a match must be different.")
        if match_format not in ("Bo1", "Bo3", "Bo5"):
            raise MatchError("Match format is invalid.")

        self._match_format = match_format
        self._teams = tuple(teams)
        self._winner: Team | None = None

    def __repr__(self) -> str:
        return f"{self.teams[0].name} vs. {self.teams[1].name}, {self.match_format}."

    def is_finished(self) -> bool:
        """
        :return: boolean value indicating whether this match has finished.
        """
        return self.winner is not None

    def has_team(self, team: Team) -> bool:
        """
        :param team: team that this match either has or does not have.
        :return: boolean value indicating whether this match has the given team.
        """
        return team in self.teams

    @property
    def winner(self) -> Team | None:
        """
        :return: winner team of this match, None if there is no winner.
        """
        return self._winner

    @winner.setter
    def winner(self, team: Team) -> None:
        """
        :param team: team that won this match.
        Raises:
            RuntimeError: if the winner is already set for this match.
            TeamError: if this team does not play in this match.
        """
        if self.is_finished():
            raise RuntimeError("The winner is already set for this match.")
        if team not in self.teams:
            raise TeamError("This team does not play in this match.")
        self._winner = team

    @property
    def loser(self) -> Team | None:
        """
        :return: loser team of this match, None if there is no loser.
        """
        if self.winner is None:
            return None
        else:
            if self.teams[0] == self.winner:
                return self.teams[1]
            else:
                return self.teams[0]

    @property
    def teams(self) -> tuple[Team, Team]:
        """
        :return: tuple of two teams in this match.
        """
        return self._teams

    @property
    def match_format(self) -> str:
        """
        :return: match format of this match.
        """
        return self._match_format


class Round:
    """
    Class Round represents a single Round in the competition.
    """

    def __init__(self, round_number: int, matches: Sequence[Match]) -> None:
        """
        Initializes and validates input values.
        :param round_number: round number (1 to 5) within the stage.
        :param matches: sequence of matches within this round.
        Raises:
            RoundError: if this round has no matches.
            RoundError: if the round number is outside the allowed range.
            TeamError: if at least one team exists in multiple matches within this round.
        """

        if not matches:
            raise RoundError("A round must have at least one match.")
        if round_number not in range(1, 6):
            raise RoundError("Round number must be between 1 and 5.")

        self._round_number = round_number
        self._matches = tuple(matches)

        if len(self.teams) != (len(self.matches) * 2):
            raise TeamError("A team can only be in one match at a time.")

    def __repr__(self) -> str:
        round_str = f"Round {self.round_number}."
        for m in self.matches:
            round_str += f"\n{m}"
        return round_str

    def is_finished(self) -> bool:
        """
        :return: A boolean value indicating whether all the Matches in this Round have finished.
        """
        return all(match.is_finished() for match in self.matches)

    def contains_team(self, team: Team) -> bool:
        """
        :param team: team that this round either has or does not have.
        :return: boolean value indicating whether this round has the given team.
        """
        return team in self.teams

    def find_match(self, team: Team) -> Match | None:
        """
        :param team: team that this round either has or does not have.
        :return: match that contains the given team, None if this team is not in this round.
        """
        return next((match for match in self.matches if match.has_team(team)), None)

    @property
    def teams(self) -> set[Team]:
        """
        :return: teams participating in this round.
        """
        return {team for match in self.matches for team in match.teams}

    @property
    def matches(self) -> tuple[Match, ...]:
        """
        :return: matches in this round.
        """
        return tuple(self._matches)

    @property
    def round_number(self) -> int:
        """
        :return: round number of this round; int.
        """
        return self._round_number


class Base(ABC):
    """
    Class Base represents a single base of the Stage/Playoffs in the competition.
    """

    def __init__(self, name: str, teams: Sequence[Team]) -> None:
        """
        Initializes and validates input values.
        :param name: name of the stage; str.
        :param teams: sequence of teams within this stage ordered ascending by their initial seed.
        Raises:
            TeamError: if the number of teams entered is not what is specified.
            TeamError: if any team is entered more than once.
        """

        if len(teams) != len(set(teams)):
            raise TeamError("Each team must be listed in a stage only once.")

        self._teams = list(teams)
        self._check_team_count()

        self._initial_seeds: dict[Team, int] = {
            team: rank for (rank, team) in enumerate(teams, start=1)
        }
        self._rounds: list[Round] = []
        self._name = name

    def add_round(self, new_round: Round) -> None:
        """
        :param new_round: new round being added to this stage.
        Raises:
            RuntimeError: if the stage is already finished.
            RuntimeError: if the previous round still has unfinished matches.
            RoundError: if the round number of the round being added does not correspond.
            TeamError: if the teams playing in the added round do not correspond to active teams in the stage.
        """

        if self.is_finished():
            raise RuntimeError("The stage is already finished.")
        if self.rounds and (not self.rounds[-1].is_finished()):
            raise RuntimeError("The previous round is not complete.")
        if new_round.round_number != (len(self.rounds) + 1):
            raise RoundError("The round number does not correspond.")
        if new_round.teams != self.active_teams:
            raise TeamError("The round teams do not correspond to active teams.")
        self._rounds.append(new_round)

    @abstractmethod
    def is_finished(self) -> bool:
        """
        :return: boolean value indicating whether the current stage is finished.
        """
        ...

    @property
    @abstractmethod
    def active_teams(self) -> set[Team]:
        """
        :return: all active teams in the current stage right now.
        """
        ...

    @property
    def teams(self) -> set[Team]:
        """
        :return: all teams in this stage.
        """
        return set(self._teams)

    @property
    def rounds(self) -> tuple[Round, ...]:
        """
        :return: all the rounds in the stage so far.
        """
        return tuple(self._rounds)

    @property
    def name(self) -> str:
        """
        :return: name of the stage.
        """
        return self._name

    def team_wins(self, team: Team) -> int:
        """
        :param team: team whose win count is being checked.
        :return: number of wins for the given team so far.
        Raises:
            TeamError: if this team is not present in this stage.
        """
        self._check_team(team)
        return [match.winner for match in self._all_matches()].count(team)

    def team_losses(self, team: Team) -> int:
        """
        :param team: team whose loss count is being checked.
        :return: number of losses for the given team so far.
        Raises:
            TeamError: if this team is not present in this stage.
        """
        self._check_team(team)
        return [match.loser for match in self._all_matches()].count(team)

    def team_initial_seed(self, team: Team) -> int:
        """
        :param team: team whose initial seed is being checked.
        :return: initial seeding value for the given team.
        Raises:
            TeamError: if this team is not present in this stage.
        """
        self._check_team(team)
        return self._initial_seeds[team]

    def _all_matches(self) -> list[Match]:
        return [match for r in self.rounds for match in r.matches]

    def _check_team(self, team: Team) -> None:
        if team not in self._initial_seeds:
            raise TeamError("This team is not present in this stage.")

    @abstractmethod
    def _check_team_count(self) -> None: ...


class Swiss(Base):
    """
    Class Swiss represents a single Swiss in the competition.
    """

    def is_finished(self) -> bool:
        """
        :return: boolean value indicating whether the current stage is finished.
        """
        return len(self.qualified_teams) == 8 and len(self.eliminated_teams) == 8

    @property
    def active_teams(self) -> set[Team]:
        """
        :return: all active teams in the current stage right now.
        """
        return {
            team
            for team in self.teams
            if self.team_wins(team) < 3 and self.team_losses(team) < 3
        }

    @property
    def qualified_teams(self) -> set[Team]:
        """
        :return: all qualified teams from this stage so far.
        """
        return {team for team in self.teams if self.team_wins(team) == 3}

    @property
    def eliminated_teams(self) -> set[Team]:
        """
        :return: all eliminated teams from this stage so far.
        """
        return {team for team in self.teams if self.team_losses(team) == 3}

    def team_past_opponents(self, team: Team) -> set[Team]:
        """
        :param team: team whose past opponents are being examined.
        :return: all the past opponents of the given team.
        Raises:
            TeamError: if this team is not present in this stage.
        """
        self._check_team(team)
        return {
            match.teams[0] if team == match.teams[1] else match.teams[1]
            for match in self._all_matches()
            if match.has_team(team) and match.is_finished()
        }

    def _check_team_count(self) -> None:
        if len(self.teams) != 16:
            raise TeamError("This stage must receive exactly 16 teams.")


class Playoffs(Base):
    """
    Class Playoffs represents the Playoffs in the competition.
    """

    def is_finished(self) -> bool:
        """
        :return: boolean value indicating whether the current stage is finished.
        """
        return self.champion is not None

    @property
    def active_teams(self) -> set[Team]:
        """
        :return: all active teams in the current stage right now.
        """
        return {team for team in self.teams if not self.is_eliminated(team)}

    @property
    def champion(self) -> Team | None:
        """
        :return: champion of the playoffs stage, None if there is no champion yet.
        """
        if len(self.active_teams) == 1:
            return next(iter(self.active_teams))
        return None

    def is_eliminated(self, team: Team) -> bool:
        """
        :param team: team whose tournament status is being examined.
        :return: boolean value indicating whether this team is eliminated.
        Raises:
            TeamError: if this team is not present in this stage.
        """
        return self.team_losses(team) > 0

    def _check_team_count(self) -> None:
        if len(self.teams) != 8:
            raise TeamError("This stage must receive exactly 8 teams.")
