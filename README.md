# Bridge Suit Combination Analyzer

A Python command-line tool that calculates the optimal way to play suit combinations in bridge using an imperfect-information double-dummy minimax solver.

The script evaluates the a priori success probabilities of every possible line of play for a given holding and outputs the complete first-trick conditional strategy.

## Features

- **Accurate Probabilities:** Weights the 2^M missing card (E/W) distributions accurately using hypergeometric subsets.
- **Realistic Imperfect Information:** The declarer must choose a single, consistent line of play across all unseen layouts, just like in a real bridge game.
- **Double Dummy Defense:** The defenders are assumed to see all cards and will always play optimally to minimize declarer's tricks.
- **Conditional Strategy Tree:** Exposes the full first-trick strategy — what card to lead, and exactly what to play from the other hand depending on the defender's response.
- **Verified Accuracy:** The test suite validates 34 exact scenarios from the seminal [bridge.dk Suit Combinations PDF](https://www.bridge.dk/2131/Klub1/SuitCombinations.pdf) across all categories (missing Zero HCP, J, Q, K, and A).

## Requirements

- Python 3.6+
- No external dependencies

## Usage

Run the script from your terminal and provide the North and South holdings. 

Cards formatting rules:
- Use standard characters for honors: **A, K, Q, J**
- Use **T** or **10** for the Ten.
- Use **x** for any insignificant small card.
- If a hand is void, use `--north ""` or simply omit the argument.

### Example 1: `JTxx` opposite `A8xx`

A classic complex holding where you might consider playing "small to the 8". Let's say you want to know the strategy for 2 and 3 tricks.

```bash
python main.py --north JTxx --south A8xx --target 2 3
```

**Output snippet for 3+ tricks:**
```
  Target: 3+ tricks   (40.7%)
    All first plays:
      Lead J/T    from North:  40.7% ◄ best
      Lead 5/4    from South:  33.9%
      Lead 8      from South:  27.1%
      Lead 3/2    from North:   6.8%
      Lead A      from South:   6.8%

    Strategy for Lead J/T from North (40.7%):
      East plays K (13% of layouts):
        → South plays A     :  10.2% ◄
        → South plays 8/5/4 :   3.4%
      East plays Q (35% of layouts):
        → South plays A     :  20.3% ◄
        → South plays 8     :   6.8%
        → South plays 5/4   :  13.6%
      East plays 9 (25% of layouts):
        → South plays A     :   3.4%
        → South plays 8/5/4 :  10.2% ◄
```
*Note exactly how to handle the 9: if East plays low (e.g. 9), South should successfully finesse the 8! If East covers with an honor, you win the Ace.*

### Example 2: The classic finesse (`AQ` opposite `xx`)

```bash
python main.py -n AQ -s xx -t 2
```

## Running Tests

There are 34 comprehensive tests mapped perfectly to the standard bridge tables.

To run the quick smoke tests:
```bash
python main.py --test
```

To run the complete validation suite:
```bash
python -m unittest test_suit_combinations -v
```
