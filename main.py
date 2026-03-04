"""
Bridge Suit Combination Analyzer
================================
Calculates the optimal way to play suit combinations.

- Declarer has IMPERFECT information (doesn't see E/W cards)
  → must make the SAME choice across all possible layouts.
- Defenders have PERFECT information (see all cards)
  → play optimally per-layout.

After defenders win a trick, declarer chooses which hand to lead from
(unlimited side-suit entries).

Usage:
    python main.py --north JTxx --south A8xx
    python main.py --north AQ --south xx
    python main.py --test
"""

import argparse
import math
from itertools import combinations
from collections import defaultdict

# ---------------------------------------------------------------------------
# Card constants
# ---------------------------------------------------------------------------
CARD_CHARS = "AKQJT98765432"
CHAR_TO_RANK = {c: 14 - i for i, c in enumerate(CARD_CHARS)}
RANK_TO_CHAR = {v: k for k, v in CHAR_TO_RANK.items()}

NORTH, EAST, SOUTH, WEST = 0, 1, 2, 3
POS_LABEL = {NORTH: "North", EAST: "East", SOUTH: "South", WEST: "West"}


# ---------------------------------------------------------------------------
# Utility helpers
# ---------------------------------------------------------------------------
def rank_ch(r): return RANK_TO_CHAR[r]
def hand_str(h): return "".join(rank_ch(r) for r in sorted(h, reverse=True)) if h else "—"

def parse_holding(text):
    cards, xc, i = [], 0, 0
    t = text.strip().upper()
    while i < len(t):
        ch = t[i]
        if ch == "1" and i+1 < len(t) and t[i+1] == "0":
            cards.append("T"); i += 2; continue
        if ch == "X": xc += 1
        elif ch in CHAR_TO_RANK: cards.append(ch)
        elif ch not in " -.,": raise ValueError(f"Invalid char '{ch}' in '{text}'")
        i += 1
    return cards, xc

def setup_deal(north_str, south_str):
    nc, nx = parse_holding(north_str)
    sc, sx = parse_holding(south_str)
    if set(nc) & set(sc): raise ValueError(f"Duplicate: {set(nc)&set(sc)}")
    used = set(nc) | set(sc)
    rem = [c for c in reversed(CARD_CHARS) if c not in used]
    idx = 0
    for _ in range(nx): nc.append(rem[idx]); idx += 1
    for _ in range(sx): sc.append(rem[idx]); idx += 1
    n = frozenset(CHAR_TO_RANK[c] for c in nc)
    s = frozenset(CHAR_TO_RANK[c] for c in sc)
    m = frozenset(CHAR_TO_RANK[c] for c in rem[idx:])
    return n, s, m

def layout_probability(ec, tm, ve=13, vw=13):
    wc = tm - ec
    if ec > ve or wc > vw: return 0.0
    return (math.comb(ve, ec) * math.comb(vw, wc)
            / math.comb(ve + vw, tm) / math.comb(tm, ec))

def generate_distributions(missing):
    ml = sorted(missing)
    for k in range(len(ml)+1):
        for ec in combinations(ml, k):
            e = frozenset(ec); yield e, missing - e


# ---------------------------------------------------------------------------
# Per-layout DD solver (perfect info both sides)
# ---------------------------------------------------------------------------
_dd_cache = {}

def dd_solve(n, s, e, w, leader, trick=()):
    """Double-dummy solve for ONE layout. Returns max NS tricks."""
    st = (n, s, e, w, leader, trick)
    if st in _dd_cache: return _dd_cache[st]
    hands = {NORTH: n, EAST: e, SOUTH: s, WEST: w}
    nxt = leader if not trick else (trick[0][0] + len(trick)) % 4
    hand = hands[nxt]

    if not hand:
        if not trick:
            _dd_cache[st] = 0; return 0
        nt = trick + ((nxt, -1),)
        v = _dd_resolve(hands, nt) if len(nt) == 4 else dd_solve(n, s, e, w, leader, nt)
        _dd_cache[st] = v; return v

    is_ns = nxt in (NORTH, SOUTH)
    best = -1 if is_ns else 999
    for card in hand:
        nh = dict(hands); nh[nxt] = hand - frozenset((card,))
        nt = trick + ((nxt, card),)
        v = _dd_resolve(nh, nt) if len(nt) == 4 else \
            dd_solve(nh[NORTH], nh[SOUTH], nh[EAST], nh[WEST], leader, nt)
        best = max(best, v) if is_ns else min(best, v)
    if best < 0: best = 0
    _dd_cache[st] = best; return best

def _dd_resolve(hands, trick):
    w = max(((p, r) for p, r in trick if r >= 0), key=lambda x: x[1])[0]
    ns = 1 if w in (NORTH, SOUTH) else 0
    if ns:
        return ns + dd_solve(hands[NORTH], hands[SOUTH], hands[EAST], hands[WEST], w, ())
    else:
        vn = dd_solve(hands[NORTH], hands[SOUTH], hands[EAST], hands[WEST], NORTH, ())
        vs = dd_solve(hands[NORTH], hands[SOUTH], hands[EAST], hands[WEST], SOUTH, ())
        return max(vn, vs)


def _def_best_card(n, s, e, w, leader, trick, def_pos):
    """Find defender's optimal card (minimizes NS tricks) via DD."""
    hand = e if def_pos == EAST else w
    if not hand: return -1
    best_c, best_v = None, 999
    for card in hand:
        ne = (e - frozenset((card,))) if def_pos == EAST else e
        nw = (w - frozenset((card,))) if def_pos == WEST else w
        nt = trick + ((def_pos, card),)
        nh = {NORTH: n, EAST: ne, SOUTH: s, WEST: nw}
        v = _dd_resolve(nh, nt) if len(nt) == 4 else dd_solve(n, s, ne, nw, leader, nt)
        if v < best_v: best_v = v; best_c = card
    return best_c


# ---------------------------------------------------------------------------
# Imperfect-info grouped solver
# ---------------------------------------------------------------------------
def solve_grouped(weighted_layouts, n, s, leader, trick, target):
    """
    Solve with imperfect info for declarer, perfect info for defense.

    weighted_layouts: list of (east, west, weight, tricks_won_so_far)
    target: total tricks needed (absolute, not remaining)
    Returns: total weight of layouts where declarer makes >= target tricks.
    """
    if not weighted_layouts:
        return 0.0

    # Only check termination when NOT mid-trick
    if not trick and not n and not s:
        return sum(w for _, _, w, tw in weighted_layouts if tw >= target)

    nxt = leader if not trick else (trick[0][0] + len(trick)) % 4
    is_decl = nxt in (NORTH, SOUTH)

    if is_decl:
        hand = n if nxt == NORTH else s
        if not hand:
            # Void — skip with sentinel
            nt = trick + ((nxt, -1),)
            if len(nt) == 4:
                return _resolve_grouped(weighted_layouts, n, s, nt, target)
            return solve_grouped(weighted_layouts, n, s, leader, nt, target)

        best = 0.0
        for card in hand:
            nn = (n - frozenset((card,))) if nxt == NORTH else n
            ns_ = (s - frozenset((card,))) if nxt == SOUTH else s
            nt = trick + ((nxt, card),)
            if len(nt) == 4:
                val = _resolve_grouped(weighted_layouts, nn, ns_, nt, target)
            else:
                val = solve_grouped(weighted_layouts, nn, ns_, leader, nt, target)
            best = max(best, val)
        return best
    else:
        # Defender: determine optimal card per layout, group by played card
        groups = defaultdict(list)
        for e, w, wt, tw in weighted_layouts:
            card = _def_best_card(n, s, e, w, leader, trick, nxt)
            if card == -1:
                ne, nw = e, w
            elif nxt == EAST:
                ne, nw = e - frozenset((card,)), w
            else:
                ne, nw = e, w - frozenset((card,))
            groups[card].append((ne, nw, wt, tw))

        total = 0.0
        for dc, sub in groups.items():
            nt = trick + ((nxt, dc),)
            if len(nt) == 4:
                total += _resolve_grouped(sub, n, s, nt, target)
            else:
                total += solve_grouped(sub, n, s, leader, nt, target)
        return total


def _resolve_grouped(wlayouts, n, s, trick, target):
    """Resolve completed trick, continue for all layouts in group."""
    wp = max(((p, r) for p, r in trick if r >= 0), key=lambda x: x[1])[0]
    ns_won = 1 if wp in (NORTH, SOUTH) else 0

    new_layouts = [(e, w, wt, tw + ns_won) for e, w, wt, tw in wlayouts]

    if not n and not s:
        return sum(wt for _, _, wt, tw in new_layouts if tw >= target)

    if wp in (NORTH, SOUTH):
        return solve_grouped(new_layouts, n, s, wp, (), target)
    else:
        vn = solve_grouped(new_layouts, n, s, NORTH, (), target)
        vs = solve_grouped(new_layouts, n, s, SOUTH, (), target)
        return max(vn, vs)


# ---------------------------------------------------------------------------
# First-trick conditional strategy
# ---------------------------------------------------------------------------
def first_trick_strategy(north, south, layouts, tw, lead_hand, lead_card, target):
    """
    Compute what to play from the OTHER hand after leading `lead_card`,
    conditional on what the defender plays.

    Returns dict:  defender_card -> {response_card -> pct}
    """
    nn = (north - frozenset((lead_card,))) if lead_hand == NORTH else north
    ns_ = (south - frozenset((lead_card,))) if lead_hand == SOUTH else south
    t0 = ((lead_hand, lead_card),)

    # Defender is the next player after the leader
    def_pos = (lead_hand + 1) % 4

    # Group layouts by what the defender plays
    def_groups = defaultdict(list)
    for e, w, p in layouts:
        wl_single = [(e, w, p, 0)]
        dc = _def_best_card(nn, ns_, e, w, lead_hand, t0, def_pos)
        if dc == -1:
            ne, nw = e, w
        elif def_pos == EAST:
            ne, nw = e - frozenset((dc,)), w
        else:
            ne, nw = e, w - frozenset((dc,))
        def_groups[dc].append((ne, nw, p))

    # For each defender response, try all cards from the other declarer hand
    resp_hand = ns_ if lead_hand == NORTH else nn
    resp_pos = SOUTH if lead_hand == NORTH else NORTH
    strategy = {}  # def_card -> {resp_card -> pct, "_group_weight": w}

    for dc, sub_layouts in sorted(def_groups.items(), key=lambda x: -x[0]):
        group_w = sum(p for _, _, p in sub_layouts)
        t1 = t0 + ((def_pos, dc),)

        card_pcts = {}
        best_pct = -1.0
        best_card = None

        for rc in sorted(resp_hand, reverse=True):
            rnn = (nn - frozenset((rc,))) if resp_pos == NORTH else nn
            rns = (ns_ - frozenset((rc,))) if resp_pos == SOUTH else ns_
            t2 = t1 + ((resp_pos, rc),)

            # Now 4th player (other defender) plays, then continue
            wl2 = [(e, w, p, 0) for e, w, p in sub_layouts]
            if len(t2) == 3:
                val = solve_grouped(wl2, rnn, rns, lead_hand, t2, target)
            else:
                val = _resolve_grouped(
                    [(e, w, p, 0) for e, w, p in sub_layouts],
                    rnn, rns, t2, target)
            pct = val / tw * 100 if tw > 0 else 0
            card_pcts[rc] = pct
            if pct > best_pct + 0.001:
                best_pct = pct
                best_card = rc

        strategy[dc] = {
            "responses": card_pcts,
            "best_card": best_card,
            "best_pct": best_pct,
            "group_weight": group_w / tw * 100 if tw > 0 else 0,
        }

    return strategy


# ---------------------------------------------------------------------------
# Analysis engine
# ---------------------------------------------------------------------------
def _dedup_plays(plays_with_pct):
    """Group plays that have identical percentages into one entry.
    Input:  [(hand, card, pct), ...]
    Output: [(hand, [cards], pct), ...] with duplicates merged.
    """
    seen = {}  # (hand, rounded_pct) -> [cards]
    order = []  # preserve order
    for lh, card, pct in plays_with_pct:
        key = (lh, round(pct, 1))
        if key in seen:
            seen[key].append(card)
        else:
            seen[key] = [card]
            order.append(key)
    result = []
    for key in order:
        lh, pct = key
        result.append((lh, seen[key], pct))
    return result


def _card_group_label(cards):
    """Format a list of cards as e.g. 'J/T' or 'A'."""
    return '/'.join(rank_ch(c) for c in cards)


def analyze(north_str, south_str, verbose=True, targets=None):
    global _dd_cache
    _dd_cache = {}

    north, south, missing = setup_deal(north_str, south_str)
    tm = len(missing)
    num_tricks = max(len(north), len(south))

    if verbose:
        print("=" * 64)
        print("  BRIDGE SUIT COMBINATION ANALYZER")
        print("=" * 64)
        print(f"  North : {hand_str(north)}")
        print(f"  South : {hand_str(south)}")
        print(f"  Missing: {hand_str(missing)}  ({tm} cards)")
        print(f"  Max tricks: {num_tricks}")
        print()

    layouts = []
    for east, west in generate_distributions(missing):
        prob = layout_probability(len(east), tm)
        layouts.append((east, west, prob))
    tw = sum(p for _, _, p in layouts)

    results = {}
    for target in range(num_tricks, 0, -1):
        wl = [(e, w, p, 0) for e, w, p in layouts]
        pn = solve_grouped(wl, north, south, NORTH, (), target)
        ps = solve_grouped(wl, north, south, SOUTH, (), target)
        opt = max(pn, ps) / tw * 100

        # Evaluate ALL first plays
        first_plays = ([(NORTH, c) for c in sorted(north, reverse=True)] +
                       [(SOUTH, c) for c in sorted(south, reverse=True)])
        all_plays = {}  # (lead_hand, card) -> pct
        bp, bps = -1.0, []
        for lh, card in first_plays:
            nn = (north - frozenset((card,))) if lh == NORTH else north
            ns_ = (south - frozenset((card,))) if lh == SOUTH else south
            t0 = ((lh, card),)
            wl2 = [(e, w, p, 0) for e, w, p in layouts]
            prob = solve_grouped(wl2, nn, ns_, lh, t0, target)
            pct = prob / tw * 100
            all_plays[(lh, card)] = pct
            if pct > bp + 0.001: bp = pct; bps = [(lh, card)]
            elif abs(pct - bp) < 0.001: bps.append((lh, card))

        results[target] = {
            "opt_best": opt, "best_pct": bp, "best_plays": bps,
            "all_plays": all_plays,
        }

        # Skip verbose output for targets the user didn't ask for
        if targets and target not in targets:
            continue

        if verbose:
            print(f"  Target: {target}+ tricks   ({opt:.1f}%)")

            # Deduplicate symmetric plays
            play_data = [(lh, c, all_plays[(lh, c)]) for lh, c in first_plays]
            deduped = _dedup_plays(play_data)

            print(f"    All first plays:")
            for lh, cards, pct in deduped:
                is_best = any((lh, c) in bps for c in cards)
                marker = " ◄ best" if is_best else ""
                label = _card_group_label(cards)
                print(f"      Lead {label:6s} from {POS_LABEL[lh]:5s}: "
                      f"{pct:5.1f}%{marker}")

            # Show conditional strategy for the best first play(s)
            # Pick one representative card per deduped best group
            shown = set()
            strat_plays = []
            for lh, card in bps:
                # Find which deduped group this belongs to
                for dlh, dcards, dpct in deduped:
                    if dlh == lh and card in dcards:
                        key = (dlh, tuple(dcards))
                        if key not in shown:
                            shown.add(key)
                            strat_plays.append((lh, card, dcards))
                        break

            print()
            for lh, card, card_group in strat_plays[:2]:
                label = _card_group_label(card_group)
                print(f"    Strategy for Lead {label} "
                      f"from {POS_LABEL[lh]} ({all_plays[(lh,card)]:.1f}%):")
                strat = first_trick_strategy(
                    north, south, layouts, tw, lh, card, target)
                def_name = POS_LABEL[(lh + 1) % 4]
                resp_name = POS_LABEL[SOUTH if lh == NORTH else NORTH]
                for dc, info in strat.items():
                    dc_label = rank_ch(dc) if dc >= 0 else "void"
                    gw = info['group_weight']
                    print(f"      {def_name} plays {dc_label} "
                          f"({gw:.0f}% of layouts):")
                    # Dedup response cards too
                    resp_data = [(rc, info['responses'][rc])
                                 for rc in sorted(info['responses'],
                                                  reverse=True)]
                    resp_dedup = []
                    resp_seen = {}
                    for rc, rpct in resp_data:
                        rk = round(rpct, 1)
                        if rk in resp_seen:
                            resp_seen[rk].append(rc)
                        else:
                            resp_seen[rk] = [rc]
                            resp_dedup.append(rk)
                    for rk in resp_dedup:
                        rcs = resp_seen[rk]
                        rlabel = _card_group_label(rcs)
                        best = " ◄" if info['best_card'] in rcs else ""
                        print(f"        → {resp_name} plays {rlabel:6s}: "
                              f"{rk:5.1f}%{best}")
                print()
    return results


# ---------------------------------------------------------------------------
# Smoke tests
# ---------------------------------------------------------------------------
def run_tests():
    print("=" * 64)
    print("  SMOKE TESTS")
    print("=" * 64)
    tests = [
        ("AKQT", "x",  4, 50, "AKQ10/x 4 tricks (finesse J = 50%)"),
        ("AQ",   "xx", 2, 50, "AQ/xx 2 tricks (classic finesse = 50%)"),
        ("AKQ",  "xxx",3,100, "AKQ/xxx 3 tricks = 100%"),
    ]
    ok = 0
    for ns, ss, tgt, exp, desc in tests:
        r = analyze(ns, ss, verbose=False)
        act = r[tgt]["opt_best"]
        p = abs(act - exp) <= 3
        ok += p
        print(f"  {'✓' if p else '✗'} {desc}  exp={exp}% got={act:.1f}%")
    print(f"\n  {ok}/{len(tests)} passed\n")

def main():
    ap = argparse.ArgumentParser(description="Bridge Suit Combination Analyzer")
    ap.add_argument("--north", "-n")
    ap.add_argument("--south", "-s")
    ap.add_argument("--target", "-t", type=int, nargs="+",
                    help="Show only these trick targets, e.g. --target 2 3")
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    if a.test:
        run_tests()
    elif a.north and a.south:
        analyze(a.north, a.south, targets=a.target)
    else:
        ap.print_help()

if __name__ == "__main__":
    main()
