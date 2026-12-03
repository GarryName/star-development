# STAR Table Blackjack

A playable terminal Blackjack game written in STAR. It uses STAR modules, actions, optional parameters, recursion-capable action calls, lists, dictionaries, nested data, arithmetic, booleans, loops, loop control, null, interpolation, runtime error handlers, the standard library, and persistent project-local statistics.

## Run

From the repository root, install STAR if needed and run:

```powershell
python -m pip install -e .
star examples\blackjack\main.st
```

Or change to this directory and run:

```powershell
star main.st
```

The game accepts a wager as a JSON number (for example `10`), then prompts for hit/stand and whether to play again. Enter `h` to hit, `s` to stand, and `y`/`n` to continue or stop. Invalid bets use the default bet of 10. A fresh game starts with a balance of 100.

Game statistics are saved to `blackjack_stats.json` beside `main.st`. The `files` standard module confines this save file to the game project directory. Delete that specific save file to reset a previous session.

## Rules

- One standard 52-card deck is shuffled each round.
- Number cards count as their rank; J/Q/K count as 10; aces count as 11 or 1 to avoid busting.
- Dealer stands on 17.
- Natural Blackjack pays 3:2; other wins pay 1:1; pushes return the wager.
- Splitting, insurance, and doubling down are not included.

## Project layout

- `main.st` — interactive game loop, wager validation, outcomes, and save data.
- `modules/dealer.st` — deck creation, drawing, hand scoring, and card display.
- `host_api_example.py` — demonstrates optional host event integration for embedding apps. This is separate from the standalone game CLI because the host is provided by an embedding application.
- `test_blackjack.py` — smoke/integration tests that run the STAR source with controlled input and a deterministic deck.

The standalone STAR game does not require the host API or any NVIDIA service.
