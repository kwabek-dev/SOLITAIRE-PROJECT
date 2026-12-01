import math
import random

MIN_SIZE = 5
MAX_SIZE = 13
DEFAULT_SIZE = 7
DEFAULT_TYPE = "English"
DEFAULT_MODE = "Manual"

# jump directions: straight and diagonal
SQUARE_DIRECTIONS = ((-1, 0), (1, 0), (0, -1), (0, 1),
                     (-1, -1), (-1, 1), (1, -1), (1, 1))
HEX_DIRECTIONS = ((1, 0), (-1, 0), (0, 1), (0, -1), (1, -1), (-1, 1))


class Board:
    directions = SQUARE_DIRECTIONS

    def __init__(self, size):
        if type(size) is not int or size < MIN_SIZE or size > MAX_SIZE \
                or size % 2 == 0:
            raise ValueError("Size must be an odd number from 5 to 13")
        self.size = size
        self._cells = frozenset(self._build_cells())
        self._marbles = set()
        self.reset()

    # the subclasses change these three
    def _build_cells(self):
        return set()

    @property
    def center(self):
        return (self.size // 2, self.size // 2)

    def lattice_xy(self, pos):
        return (pos[1], pos[0])

    # the board data is private, others use these methods
    @property
    def cells(self):
        return self._cells

    @property
    def marbles(self):
        return frozenset(self._marbles)

    @property
    def marble_count(self):
        return len(self._marbles)

    def has_marble(self, pos):
        return pos in self._marbles

    def is_empty_hole(self, pos):
        return pos in self._cells and pos not in self._marbles

    def reset(self):
        # every hole gets a marble except the center
        self._marbles = set(self._cells)
        self._marbles.discard(self.center)

    def set_marbles(self, positions):
        positions = set(positions)
        if not positions <= self._cells:
            raise ValueError("Marble is outside the board")
        self._marbles = positions

    def randomize(self, rng=None):
        rng = rng or random
        holes = sorted(self._cells)
        count = len(self._marbles)
        for _ in range(100):
            self._marbles = set(rng.sample(holes, count))
            if self.has_valid_moves():
                return

    def _jumped_position(self, start, end):
        """Returns the position that is jumped over, or None."""
        for dr, dc in self.directions:
            if end == (start[0] + 2 * dr, start[1] + 2 * dc):
                return (start[0] + dr, start[1] + dc)
        return None

    def is_valid_move(self, start, end):
        if not self.has_marble(start) or not self.is_empty_hole(end):
            return False
        jumped = self._jumped_position(start, end)
        return jumped is not None and self.has_marble(jumped)

    def moves_from(self, start):
        """Returns the holes the marble at start can jump into."""
        result = []
        for dr, dc in self.directions:
            end = (start[0] + 2 * dr, start[1] + 2 * dc)
            if self.is_valid_move(start, end):
                result.append(end)
        return result

    def valid_moves(self):
        moves = []
        for start in sorted(self._marbles):
            for end in self.moves_from(start):
                moves.append((start, end))
        return moves

    def make_move(self, start, end):
        """Makes the jump. Returns False if the move is not valid."""
        if not self.is_valid_move(start, end):
            return False
        jumped = self._jumped_position(start, end)
        self._marbles.remove(start)
        self._marbles.remove(jumped)
        self._marbles.add(end)
        return True

    def has_valid_moves(self):
        return len(self.valid_moves()) > 0

    def is_game_over(self):
        return not self.has_valid_moves()


class EnglishBoard(Board):
    """Cross shape. Size 7 has 33 holes."""

    def _build_cells(self):
        n = self.size
        band = n // 3
        cells = set()
        for r in range(n):
            for c in range(n):
                if band <= r <= n - 1 - band or band <= c <= n - 1 - band:
                    cells.add((r, c))
        return cells


class DiamondBoard(Board):
    """Diamond shape. Size 7 has 25 holes."""

    def _build_cells(self):
        n = self.size
        mid = n // 2
        cells = set()
        for r in range(n):
            for c in range(n):
                if abs(r - mid) + abs(c - mid) <= mid:
                    cells.add((r, c))
        return cells


class HexagonBoard(Board):
    """Hexagon shape with 6 directions. Size 7 has 37 holes.
    Positions are (q, r) numbers and the center is (0, 0)."""

    directions = HEX_DIRECTIONS

    def _build_cells(self):
        radius = self.size // 2
        cells = set()
        for q in range(-radius, radius + 1):
            for r in range(-radius, radius + 1):
                if abs(q + r) <= radius:
                    cells.add((q, r))
        return cells

    @property
    def center(self):
        return (0, 0)

    def lattice_xy(self, pos):
        q, r = pos
        return (q + r / 2, r * math.sqrt(3) / 2)


BOARD_TYPES = {"English": EnglishBoard,
               "Hexagon": HexagonBoard,
               "Diamond": DiamondBoard}


def create_board(board_type, size):
    if board_type not in BOARD_TYPES:
        raise ValueError("Unknown board type: " + str(board_type))
    return BOARD_TYPES[board_type](size)


class SolitaireGame:
    mode = ""
    player_moves = False   # does a human make the moves?
    auto_plays = False     # does the computer make the moves?

    def __init__(self, board_type=DEFAULT_TYPE, size=DEFAULT_SIZE, rng=None):
        self._board = create_board(board_type, size)
        self._board_type = board_type
        self._size = size
        self._rng = rng or random.Random()
        self._moves_made = 0
        self._record = None    # a GameRecord while the game is recorded

    @property
    def board(self):
        return self._board

    @property
    def board_type(self):
        return self._board_type

    @property
    def size(self):
        return self._size

    @property
    def moves_made(self):
        return self._moves_made

    def new_game(self, board_type=None, size=None):
        if board_type is None:
            board_type = self._board_type
        if size is None:
            size = self.size
        board = create_board(board_type, size)  # error here keeps old game
        self._board = board
        self._board_type = board_type
        self._size = size
        self._moves_made = 0
        self._record = None    # a new game is not recorded until asked

    @property
    def record(self):
        return self._record

    def start_recording(self):
        """Starts recording this game. Returns the new GameRecord."""
        self._record = GameRecord(self._board_type, self._size, self.mode)
        return self._record

    def _record_randomize(self):
        if self._record is not None:
            self._record.add_randomize(self.board.marbles)

    @property
    def marble_count(self):
        return self.board.marble_count

    def _do_move(self, start, end):
        """Makes a move on the board and counts it."""
        if self.is_game_over():
            return False
        moved = self.board.make_move(start, end)
        if moved:
            self._moves_made += 1
            if self._record is not None:
                self._record.add_move(start, end)
        return moved

    def make_move(self, start, end):
        """A move chosen by the player. Subclasses decide if it is allowed."""
        return False

    def randomize(self):
        return False

    def is_game_over(self):
        return self.board.is_game_over()

    def is_won(self):
        return self.is_game_over() and self.board.marble_count == 1

    def rating(self):
        """Rating after the game is over (empty text while playing)."""
        if not self.is_game_over():
            return ""
        left = self.board.marble_count
        if left == 1:
            return "Outstanding"
        if left == 2:
            return "Very Good"
        if left == 3:
            return "Good"
        return "Average"


class ManualGame(SolitaireGame):
    """A human plays. Moves come from make_move and the player can
    randomize the board."""

    mode = "Manual"
    player_moves = True

    def make_move(self, start, end):
        return self._do_move(start, end)

    def randomize(self):
        if self.is_game_over():
            return False
        self.board.randomize(self._rng)
        self._record_randomize()
        return True


class AutomatedGame(SolitaireGame):
    """The computer plays by picking random valid moves.
    Moves from the player are not accepted."""

    mode = "Automated"
    auto_plays = True

    def make_move(self, start, end):
        return False

    def auto_move(self):
        """Makes one random valid move. Returns it, or None if over."""
        moves = self.board.valid_moves()
        if not moves:
            return None
        start, end = self._rng.choice(moves)
        self._do_move(start, end)
        return (start, end)

    def play_to_end(self):
        while self.auto_move() is not None:
            pass


GAME_MODES = {"Manual": ManualGame,
              "Automated": AutomatedGame}


def create_game(mode, board_type=DEFAULT_TYPE, size=DEFAULT_SIZE, rng=None):
    if mode not in GAME_MODES:
        raise ValueError("Unknown game mode: " + str(mode))
    return GAME_MODES[mode](board_type, size, rng)


def position_to_text(pos):
    return "%d,%d" % pos


def text_to_position(text):
    row, col = text.split(",")
    return (int(row), int(col))


class GameRecord:
    """A recorded game: how it started, then every move and randomize.
    It can be turned into text and back, so it can be saved in a file."""

    HEADER = "SOLITAIRE RECORD"

    def __init__(self, board_type, size, mode):
        self.board_type = board_type
        self.size = size
        self.mode = mode
        self.events = []   # ("MOVE", start, end) or ("RANDOMIZE", marbles)

    def add_move(self, start, end):
        self.events.append(("MOVE", start, end))

    def add_randomize(self, marbles):
        self.events.append(("RANDOMIZE", sorted(marbles)))

    def to_text(self):
        lines = [self.HEADER,
                 "type=" + self.board_type,
                 "size=" + str(self.size),
                 "mode=" + self.mode]
        for event in self.events:
            if event[0] == "MOVE":
                lines.append("MOVE %s %s" % (position_to_text(event[1]),
                                             position_to_text(event[2])))
            else:
                places = ";".join(position_to_text(p) for p in event[1])
                lines.append("RANDOMIZE " + places)
        return "\n".join(lines) + "\n"

    @classmethod
    def from_text(cls, text):
        """Reads a record from text. Raises ValueError if it is not valid."""
        try:
            lines = [line.strip() for line in text.splitlines() if line.strip()]
            if len(lines) < 4 or lines[0] != cls.HEADER:
                raise ValueError("Not a Solitaire record")
            head = dict(line.split("=", 1) for line in lines[1:4])
            record = cls(head["type"], int(head["size"]), head["mode"])
            create_game(record.mode, record.board_type, record.size)  # check
            for line in lines[4:]:
                words = line.split()
                if words[0] == "MOVE" and len(words) == 3:
                    record.add_move(text_to_position(words[1]),
                                    text_to_position(words[2]))
                elif words[0] == "RANDOMIZE" and len(words) == 2:
                    places = [text_to_position(p) for p in words[1].split(";")]
                    record.add_randomize(places)
                else:
                    raise ValueError("Bad line: " + line)
        except (KeyError, IndexError):
            raise ValueError("Not a Solitaire record")
        return record

    def save(self, path):
        with open(path, "w") as file:
            file.write(self.to_text())

    @classmethod
    def load(cls, path):
        with open(path) as file:
            return cls.from_text(file.read())


class Replayer:
    """Plays a GameRecord back one step at a time on a fresh game."""

    def __init__(self, record):
        self._record = record
        self._step = 0
        self._game = create_game(record.mode, record.board_type, record.size)

    @property
    def game(self):
        return self._game

    @property
    def step(self):
        return self._step

    @property
    def total_steps(self):
        return len(self._record.events)

    def has_next(self):
        return self._step < self.total_steps

    def next_step(self):
        """Does the next recorded move or randomize. Returns the event."""
        event = self._record.events[self._step]
        board = self._game.board
        if event[0] == "MOVE":
            if not board.make_move(event[1], event[2]):
                raise ValueError("The record has a move that is not valid")
        else:
            board.set_marbles(event[1])
        self._step += 1
        return event