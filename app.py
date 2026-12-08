"""
Move-In Packing Priority (Merge Sort)
=================================================
CISC 121 Final Project

Author: Hansen Zou
Created: December 7th, 2026
Last Modified: December 7th, 2026

Problem   : When moving house, in what order should boxes/items be unpacked
            (and therefore loaded onto the truck, in reverse)?
Algorithm : Merge Sort, written by hand. No sorted(), list.sort(), min(), max()
            or membership search (`x in list`) is used inside the sorting code.
            (sorted() is only used in test_app.py to double-check the results.)
Interface : Gradio. Every split / comparison / merge is recorded as a "step"
            and can be played back as an animation.

DATA TYPES (stated explicitly, as the assignment asks)
  * The user types text, one item per line:  label, weight_kg, fragility, priority
  * Each valid line becomes a Python dict:
        {"id": int, "label": str, "weight": float,
         "fragility": int (1-5), "priority": int (1-5), "score": float}
  * The list being sorted is a Python list of those dicts.
  * Each recorded animation step is a dict (see record() below).

HOW THE FILE IS ORGANISED
  1. Settings            - limits and the priority-score rule (easy to tweak)
  2. Input handling      - read and validate what the user typed
  3. Merge Sort          - the algorithm, which also records steps for the animation
  4. Rendering           - turns one recorded step into HTML (bars + cards)
  5. Gradio interface    - buttons, slider, timer and the functions behind them
"""

import html
import math
import os
import random

import gradio as gr

# =============================================================================
# 1. SETTINGS
# =============================================================================
MAX_ITEMS = 15          # keeps the animation readable (and short enough to follow)
MAX_LABEL_LENGTH = 30
MAX_WEIGHT_KG = 1000

# ---- The single "priority score" rule --------------------------------------
#   score = 10 * priority + 1.5 * fragility - (weight capped at 30 kg) / 10
# Priority (1-5) decides the tier: one priority level is worth 10 points, while
# fragility and weight together can move an item by at most 9 points, so they
# only re-order items INSIDE a tier. A HIGHER score is unpacked EARLIER.
PRIORITY_POINTS = 10
FRAGILITY_POINTS = 1.5
WEIGHT_CAP_KG = 30
WEIGHT_DIVISOR = 10

# A scrambled example so the animation has something to do.
EXAMPLE_TEXT = """Books, 20, 1, 1
Kitchen plates, 8, 5, 4
Phone chargers, 0.5, 2, 5
Toolbox, 12, 1, 2
Flat-screen TV, 15, 5, 3
Bedding and pillows, 6, 1, 5
Photo frames, 4, 5, 1
Laptop bag, 3, 5, 5
Winter coats, 7, 1, 3
Toiletries, 2, 2, 5
Desk lamp, 3, 4, 2
Cookware, 9, 2, 4"""

# Items used by the "Add random item" button: (label, weight_kg, fragility, priority)
RANDOM_POOL = [
    ("Laptop bag", 3, 5, 5), ("Bedding and pillows", 6, 1, 5), ("Toiletries", 2, 2, 5),
    ("Phone chargers", 0.5, 2, 5), ("Kitchen plates", 8, 5, 4), ("Cookware", 9, 2, 4),
    ("Coffee maker", 3, 4, 4), ("Flat-screen TV", 15, 5, 3), ("Winter coats", 7, 1, 3),
    ("Mini fridge", 25, 2, 3), ("Desk lamp", 3, 4, 2), ("Toolbox", 12, 1, 2),
    ("Board games", 5, 1, 2), ("Photo frames", 4, 5, 1), ("Books", 20, 1, 1),
    ("Yoga mat", 1, 1, 1), ("Houseplants", 6, 4, 2), ("Vacuum cleaner", 7, 2, 3),
]


def priority_score(weight, fragility, priority):
    """Turn (weight, fragility, priority) into ONE number. Higher = unpack sooner."""
    capped_weight = weight
    if capped_weight > WEIGHT_CAP_KG:       # very heavy items all get the same penalty
        capped_weight = WEIGHT_CAP_KG
    score = (PRIORITY_POINTS * priority
             + FRAGILITY_POINTS * fragility
             - capped_weight / WEIGHT_DIVISOR)
    return round(score, 2)                  # rounding makes "equal scores" really equal


# =============================================================================
# 2. INPUT HANDLING  (read + validate; never crash on bad input)
# =============================================================================
def to_float(text):
    """Convert text to a finite float, or return None if that is not possible."""
    try:
        number = float(text)
    except ValueError:
        return None
    if not math.isfinite(number):           # rejects 'nan' and 'inf'
        return None
    return number


def to_whole_1_to_5(text):
    """Convert text to an int from 1 to 5, or return None."""
    try:
        number = int(text)                  # int("4.5") fails, which is what we want
    except ValueError:
        return None
    if number < 1 or number > 5:
        return None
    return number


def parse_items(text):
    """
    Read the text box. Returns (items, errors).
    * items  - list of item dicts (empty if anything is wrong)
    * errors - list of friendly messages that include the line number
    """
    items = []
    errors = []
    used_labels = set()

    for line_number, raw_line in enumerate((text or "").splitlines(), start=1):
        line = raw_line.strip()
        if line == "" or line.startswith("#"):      # blank lines and comments are ignored
            continue

        parts = [piece.strip() for piece in line.split(",")]
        if len(parts) != 4:
            errors.append(f"Line {line_number}: expected 4 values separated by commas "
                          f"(label, weight, fragility, priority) but found {len(parts)}.")
            continue

        label, weight_text, fragility_text, priority_text = parts
        problems = []

        if label == "":
            problems.append("the label is empty")
        elif len(label) > MAX_LABEL_LENGTH:
            problems.append(f"the label is longer than {MAX_LABEL_LENGTH} characters")
        elif label.lower() in used_labels:
            problems.append(f'"{label}" is already used (labels must be unique)')

        weight = to_float(weight_text)
        if weight is None:
            problems.append(f'weight "{weight_text}" is not a number (example: 2.5)')
        elif weight <= 0 or weight > MAX_WEIGHT_KG:
            problems.append(f"weight must be greater than 0 and at most {MAX_WEIGHT_KG} kg")

        fragility = to_whole_1_to_5(fragility_text)
        if fragility is None:
            problems.append(f'fragility "{fragility_text}" must be a whole number from 1 to 5')

        priority = to_whole_1_to_5(priority_text)
        if priority is None:
            problems.append(f'priority "{priority_text}" must be a whole number from 1 to 5')

        if problems:
            errors.append(f"Line {line_number}: " + "; ".join(problems) + ".")
            continue

        used_labels.add(label.lower())
        items.append({
            "id": len(items),               # position in the ORIGINAL list
            "label": label,
            "weight": weight,
            "fragility": fragility,
            "priority": priority,
            "score": priority_score(weight, fragility, priority),
        })

    if len(items) == 0 and len(errors) == 0:
        errors.append("The list is empty. Type at least one item, or click 'Load example list'.")
    if len(items) > MAX_ITEMS:
        errors.append(f"There are {len(items)} items but the maximum is {MAX_ITEMS} "
                      f"(so the animation stays easy to follow). Please remove some.")
    if len(errors) > 0:
        return [], errors
    return items, []


# =============================================================================
# 3. MERGE SORT  (written by hand; also records "steps" for the animation)
# =============================================================================
# Merge Sort in one sentence: split the list in half until every piece has one
# item (one item is already sorted), then merge neighbouring pieces back
# together by repeatedly taking the better front item.
#
# We sort by score from HIGHEST to LOWEST, because the highest score is unpacked first.

def record(log, arr, kind, message, lo=None, mid=None, hi=None,
           left=(), right=(), out=(), picked=None):
    """
    Save a snapshot of what is happening right now (used later to draw the animation).
    kind is one of: "start", "split", "compare", "merged", "done".
    Only ids are stored for the item lists, so the snapshot stays small.
    """
    log["steps"].append({
        "kind": kind,
        "message": message,
        "order": [item["id"] for item in arr],     # whole list at this moment
        "lo": lo, "mid": mid, "hi": hi,            # the range being worked on
        "left": [item["id"] for item in left],     # items still waiting in the left run
        "right": [item["id"] for item in right],   # items still waiting in the right run
        "out": [item["id"] for item in out],       # merged list built so far
        "picked": picked,                          # id of the item just placed (or None)
    })


def positions_text(lo, hi):
    """Human-friendly, 1-based position text, e.g. 'position 3' or 'positions 3-6'."""
    if lo == hi:
        return f"position {lo + 1}"
    return f"positions {lo + 1}-{hi + 1}"


def merge(arr, lo, mid, hi, log):
    """
    Merge two already-sorted runs, arr[lo..mid] and arr[mid+1..hi],
    into one sorted run stored back in arr[lo..hi].
    """
    left = arr[lo:mid + 1]          # copy of the left run  (slicing only copies, it does not sort)
    right = arr[mid + 1:hi + 1]     # copy of the right run
    out = []                        # the merged result is built here
    i = 0                           # index of the front item of the left run
    j = 0                           # index of the front item of the right run

    # Compare the two front items; the better (higher-score) one moves to `out`.
    while i < len(left) and j < len(right):
        a = left[i]
        b = right[j]
        log["comparisons"] += 1

        if a["score"] >= b["score"]:
            # '>=' (not '>') means: on a tie the LEFT item goes first. Left items were
            # entered earlier, so equal items keep their original order (a "stable" sort).
            winner = a
            i += 1
            if a["score"] > b["score"]:
                reason = f'{a["label"]} has the higher score, so it moves to the merged list.'
            else:
                reason = ("The scores are equal, so the left item goes first. "
                          "That keeps the original order (this is called a stable sort).")
        else:
            winner = b
            j += 1
            reason = f'{b["label"]} has the higher score, so it moves to the merged list.'

        out.append(winner)
        record(log, arr, "compare",
               f'Compare #{log["comparisons"]}: {a["label"]} (score {a["score"]:g}) '
               f'against {b["label"]} (score {b["score"]:g}). {reason}',
               lo=lo, mid=mid, hi=hi,
               left=left[i:], right=right[j:], out=out, picked=winner["id"])

    # One run is now empty. The other run is already sorted, so copy what is left.
    if i < len(left):
        leftovers = left[i:]
        empty_side, other_side = "right", "left"
    else:
        leftovers = right[j:]
        empty_side, other_side = "left", "right"
    for item in leftovers:
        out.append(item)

    # Write the merged result back into the main list.
    for offset in range(len(out)):
        arr[lo + offset] = out[offset]

    names = ", ".join(item["label"] for item in leftovers)
    record(log, arr, "merged",
           f'The {empty_side} run is empty, so the rest of the {other_side} run ({names}) is copied '
           f'over as it is (it is already in order). {positions_text(lo, hi).capitalize()} are now sorted.',
           lo=lo, mid=mid, hi=hi, out=out)


def merge_sort(arr, lo, hi, log):
    """Recursively sort arr[lo..hi] (both ends included)."""
    if lo >= hi:                    # base case: 0 or 1 item is already sorted
        return

    mid = (lo + hi) // 2            # middle index
    record(log, arr, "split",
           f"Split: {positions_text(lo, hi)} ({hi - lo + 1} items) are cut into a left half "
           f"({positions_text(lo, mid)}) and a right half ({positions_text(mid + 1, hi)}).",
           lo=lo, mid=mid, hi=hi,
           left=arr[lo:mid + 1], right=arr[mid + 1:hi + 1])

    merge_sort(arr, lo, mid, log)           # 1) sort the left half
    merge_sort(arr, mid + 1, hi, log)       # 2) sort the right half
    merge(arr, lo, mid, hi, log)            # 3) merge the two sorted halves


def merge_sort_with_steps(items):
    """
    Sort `items` by score (highest first) using Merge Sort.
    Returns (sorted_items, steps, comparisons). The original list is not changed.
    """
    arr = list(items)                       # work on a copy
    log = {"steps": [], "comparisons": 0}

    record(log, arr, "start",
           "Start: this is your list in the order you typed it. Merge Sort will split the list "
           "into halves until every piece has one item, then merge the pieces back together "
           "with the highest score first.")
    merge_sort(arr, 0, len(arr) - 1, log)
    record(log, arr, "done",
           f"Finished! The list is sorted with the highest score first, so unpack from left to "
           f"right. Merge Sort needed {log['comparisons']} comparisons for {len(arr)} items.")
    return arr, log["steps"], log["comparisons"]


# =============================================================================
# 4. RENDERING  (one recorded step -> HTML)
# =============================================================================
APP_CSS = """
.mp-wrap { color: var(--body-text-color); }
.mp-banner { border: 1px solid var(--border-color-primary); border-left: 6px solid #6366f1;
             border-radius: 8px; padding: 10px 14px; margin-bottom: 12px;
             background: var(--background-fill-secondary); }
.mp-step { font-size: 13px; font-weight: 600; opacity: .75; }
.mp-msg { font-size: 16px; line-height: 1.45; margin-top: 4px; }
.mp-caption { font-size: 12px; opacity: .7; margin-bottom: 4px; }
.mp-chart { display: flex; gap: 6px; overflow-x: auto; padding-bottom: 4px; margin-bottom: 10px; }
.mp-col { flex: 1 0 58px; min-width: 0; max-width: 96px; text-align: center; }
.mp-col.mp-dim { opacity: .28; }
.mp-plot { height: 140px; display: flex; flex-direction: column;
           justify-content: flex-end; align-items: center; }
.mp-score { font-size: 11px; margin-bottom: 2px; }
.mp-bar { width: 100%; border-radius: 6px 6px 0 0; }
.mp-label { font-size: 11px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
            border-top: 2px solid var(--border-color-primary); padding-top: 3px; }
.mp-pos { font-size: 10px; opacity: .6; }
.mp-bar.mp-idle { background: #94a3b8; }
.mp-bar.mp-left { background: #3b82f6; }
.mp-bar.mp-right { background: #f59e0b; }
.mp-bar.mp-out { background: #22c55e; }
.mp-row { margin: 8px 0; }
.mp-rowtitle { font-size: 13px; font-weight: 600; margin-bottom: 4px; }
.mp-cards { display: flex; flex-wrap: wrap; gap: 8px; }
.mp-card { border: 2px solid; border-radius: 8px; padding: 6px 10px; min-width: 120px;
           font-size: 13px; line-height: 1.35; }
.mp-card small { opacity: .8; }
.mp-card.mp-left { border-color: #3b82f6; background: rgba(59,130,246,.15); }
.mp-card.mp-right { border-color: #f59e0b; background: rgba(245,158,11,.15); }
.mp-card.mp-out { border-color: #22c55e; background: rgba(34,197,94,.15); }
.mp-front { box-shadow: 0 0 0 3px #a855f7; }
.mp-placed { box-shadow: 0 0 0 3px #facc15; }
.mp-empty { font-size: 13px; opacity: .6; font-style: italic; }
.mp-legend { display: flex; flex-wrap: wrap; gap: 6px 16px; font-size: 12px; margin-top: 12px; }
.mp-swatch { display: inline-block; width: 12px; height: 12px; border-radius: 3px;
             margin-right: 5px; vertical-align: -1px; }
.mp-ring { background: transparent; border: 2px solid; }
.mp-placeholder { border: 2px dashed var(--border-color-primary); border-radius: 10px;
                  padding: 28px 20px; text-align: center; line-height: 1.6; }
"""

STEP_NAMES = {"start": "Start", "split": "Split", "compare": "Compare and place",
              "merged": "Merge finished", "done": "Finished"}

LEGEND_HTML = """
<div class="mp-legend">
  <span><span class="mp-swatch" style="background:#3b82f6"></span>left run / left half</span>
  <span><span class="mp-swatch" style="background:#f59e0b"></span>right run / right half</span>
  <span><span class="mp-swatch" style="background:#22c55e"></span>merged (in order)</span>
  <span><span class="mp-swatch mp-ring" style="border-color:#a855f7"></span>next item to compare</span>
  <span><span class="mp-swatch mp-ring" style="border-color:#facc15"></span>item just placed</span>
  <span><span class="mp-swatch" style="background:#94a3b8;opacity:.4"></span>not involved in this step</span>
</div>
"""

PLACEHOLDER_HTML = """
<div class="mp-wrap"><div class="mp-placeholder">
  <b>Your step-by-step animation will appear here.</b><br>
  1. Click <i>Load example list</i> (or type your own items).<br>
  2. Click <i>Sort my list with Merge Sort</i>.<br>
  3. Watch the list split into halves and merge back together in order.
</div></div>
"""


def card_html(item, role, ring=""):
    """One item drawn as a small card."""
    return (f'<div class="mp-card mp-{role} {ring}">'
            f'<b>{html.escape(item["label"])}</b><br>'
            f'score {item["score"]:g}<br>'
            f'<small>priority {item["priority"]}, fragility {item["fragility"]}, '
            f'{item["weight"]:g} kg</small></div>')


def row_html(title, ids, items, role, mark_front=False, placed_id=None):
    """A titled row of cards (e.g. 'Left run')."""
    cards = ""
    for position, item_id in enumerate(ids):
        ring = ""
        if mark_front and position == 0:
            ring = "mp-front"               # the front item is the next one to be compared
        if placed_id is not None and item_id == placed_id:
            ring = "mp-placed"
        cards += card_html(items[item_id], role, ring)
    if cards == "":
        cards = '<span class="mp-empty">(empty)</span>'
    return (f'<div class="mp-row"><div class="mp-rowtitle">{title}</div>'
            f'<div class="mp-cards">{cards}</div></div>')


def render_frame(step, items, index, total):
    """Draw one recorded step: a banner, a bar chart of the whole list, and the 'workspace'."""
    kind = step["kind"]
    order = step["order"]
    lo, mid, hi = step["lo"], step["mid"], step["hi"]

    # --- decide each item's colour for this step ---
    if kind == "start":
        default_role = "idle"
    elif kind == "done":
        default_role = "out"
    else:
        default_role = "dim"                # items that are not part of this step fade out
    roles = {item_id: default_role for item_id in order}

    if kind == "split":
        for pos in range(lo, hi + 1):
            roles[order[pos]] = "left" if pos <= mid else "right"
    elif kind == "compare":
        for item_id in step["left"]:
            roles[item_id] = "left"
        for item_id in step["right"]:
            roles[item_id] = "right"
        for item_id in step["out"]:
            roles[item_id] = "out"
    elif kind == "merged":
        for pos in range(lo, hi + 1):
            roles[order[pos]] = "out"

    # --- bar chart of the whole list (bar height = score) ---
    top_score = items[0]["score"]
    for item in items:
        if item["score"] > top_score:
            top_score = item["score"]

    columns = ""
    for pos, item_id in enumerate(order):
        item = items[item_id]
        role = roles[item_id]
        height = 14 + int(110 * item["score"] / top_score)
        col_class = "mp-col mp-dim" if role == "dim" else "mp-col"
        bar_role = "idle" if role == "dim" else role
        label = html.escape(item["label"])
        columns += (f'<div class="{col_class}" title="{label} (score {item["score"]:g})">'
                    f'<div class="mp-plot"><div class="mp-score">{item["score"]:g}</div>'
                    f'<div class="mp-bar mp-{bar_role}" style="height:{height}px"></div></div>'
                    f'<div class="mp-label">{label}</div>'
                    f'<div class="mp-pos">{pos + 1}</div></div>')

    # --- the workspace under the chart ---
    if kind == "split":
        workspace = (row_html("Left half (will be sorted first)", step["left"], items, "left")
                     + row_html("Right half (will be sorted next)", step["right"], items, "right"))
    elif kind == "compare":
        workspace = (row_html("Left run (already sorted, waiting)", step["left"], items, "left", mark_front=True)
                     + row_html("Right run (already sorted, waiting)", step["right"], items, "right", mark_front=True)
                     + row_html("Merged list so far (best score first)", step["out"], items, "out",
                                placed_id=step["picked"]))
    elif kind == "merged":
        workspace = row_html("Merged result (now in order)", step["out"], items, "out")
    elif kind == "done":
        workspace = row_html("Final order: unpack from left to right", order, items, "out")
    else:
        workspace = ""

    return (f'<div class="mp-wrap">'
            f'<div class="mp-banner"><div class="mp-step">Step {index + 1} of {total}: {STEP_NAMES[kind]}</div>'
            f'<div class="mp-msg">{html.escape(step["message"])}</div></div>'
            f'<div class="mp-caption">Bar height = priority score (taller bars are unpacked sooner). '
            f'The small number under each bar is its position in the list.</div>'
            f'<div class="mp-chart">{columns}</div>'
            f'{workspace}{LEGEND_HTML}</div>')


# =============================================================================
# 5. GRADIO INTERFACE
# =============================================================================
TABLE_HEADERS = ["Unpack order", "Load-truck order", "Item", "Priority (1-5)",
                 "Fragility (1-5)", "Weight (kg)", "Score"]

HOW_TO = """
**1. Enter your items**, one per line, in this format: `label, weight_kg, fragility, priority`
&nbsp;&nbsp;Example: `Laptop bag, 3, 5, 5`

- **weight_kg**: a number above 0 (up to 1000)
- **fragility**: a whole number from 1 (sturdy) to 5 (very fragile)
- **priority**: a whole number from 1 (can wait) to 5 (needed on day one)
- Up to 15 items, and every label must be different. Blank lines and lines starting with `#` are ignored.

**2.** Or click **Load example list** / **Add random item** to get started quickly.

**3. Click "Sort my list with Merge Sort".** The animation starts by itself. Use
**Pause**, **Previous step**, **Next step**, the step slider and the speed slider to follow it at your own pace.

**4.** Read the colour legend under the animation, then check the final table at the bottom.
"""

SCORE_RULE = """
**How the priority score works**

`score = 10 × priority + 1.5 × fragility − (weight, capped at 30 kg) ÷ 10`

The **highest score is unpacked first**. Priority decides the tier. Fragility and weight only
re-order items inside the same tier: fragile things come out sooner (so they are not left in a box
to get damaged) and heavy things come out slightly later. Items with equal scores keep the order you typed them.
"""


def paused_updates():
    """The three outputs that put the animation into the 'paused' state."""
    return False, gr.Timer(active=False), gr.Button(value="▶ Play")


def build_table(sorted_items):
    """Rows for the final results table."""
    rows = []
    total = len(sorted_items)
    for index, item in enumerate(sorted_items):
        rows.append([index + 1, total - index, item["label"], item["priority"],
                     item["fragility"], item["weight"], item["score"]])
    return rows


def build_summary(sorted_items, comparisons, step_count):
    """Plain-language explanation of the result, shown above the animation."""
    total = len(sorted_items)
    first = sorted_items[0]
    last = sorted_items[total - 1]
    if total == 1:
        return (f"### ✅ Only one item\n**{html.escape(first['label'])}** is the only item, "
                f"so there is nothing to reorder. Add more items to see Merge Sort at work.")
    return (f"### ✅ Sorted {total} items with Merge Sort\n"
            f"- **Unpack first:** {html.escape(first['label'])} (score {first['score']:g})\n"
            f"- **Unpack last:** {html.escape(last['label'])} (score {last['score']:g})\n"
            f"- **Loading the truck:** go the other way round. Load **{html.escape(last['label'])}** first "
            f"and **{html.escape(first['label'])}** last, so the things you need first are closest to the door.\n"
            f"- Merge Sort made **{comparisons} comparisons**. The animation has **{step_count} steps**.")


def on_sort(text):
    """Runs when the user clicks 'Sort'. Validates, sorts, and prepares the animation."""
    items, errors = parse_items(text)

    if errors:                                              # ---- bad input ----
        shown = errors[:8]
        message = "### ❌ Please fix your list and try again\n" + "\n".join(f"- {e}" for e in shown)
        if len(errors) > len(shown):
            message += f"\n- ...and {len(errors) - len(shown)} more problem(s)."
        return (message, PLACEHOLDER_HTML, [], None, None,
                gr.Slider(minimum=0, maximum=1, value=0, step=1, interactive=False),
                *paused_updates())

    sorted_items, steps, comparisons = merge_sort_with_steps(items)     # ---- good input ----
    return (build_summary(sorted_items, comparisons, len(steps)),
            render_frame(steps[0], items, 0, len(steps)),
            build_table(sorted_items),
            steps, items,
            gr.Slider(minimum=0, maximum=len(steps) - 1, value=0, step=1, interactive=True),
            True, gr.Timer(active=True), gr.Button(value="⏸ Pause"))   # start playing automatically


def show_step(step_index, steps, items):
    """Draw whichever step the slider points at."""
    if not steps:
        return PLACEHOLDER_HTML
    index = int(step_index)
    if index < 0:
        index = 0
    if index > len(steps) - 1:
        index = len(steps) - 1
    return render_frame(steps[index], items, index, len(steps))


def step_back(step_index):
    index = int(step_index) - 1
    if index < 0:
        index = 0
    return (index, *paused_updates())


def step_forward(step_index, steps):
    if not steps:
        return (0, *paused_updates())
    index = int(step_index) + 1
    if index > len(steps) - 1:
        index = len(steps) - 1
    return (index, *paused_updates())


def on_play_pause(step_index, steps, playing):
    """The Play / Pause / Replay button."""
    if not steps:
        return (0, *paused_updates())
    if playing:
        return (step_index, *paused_updates())
    index = int(step_index)
    if index >= len(steps) - 1:                             # at the end: start again
        index = 0
    return index, True, gr.Timer(active=True), gr.Button(value="⏸ Pause")


def on_tick(step_index, steps):
    """Called by the timer: move the animation forward by one step."""
    if not steps:
        return (0, *paused_updates())
    index = int(step_index) + 1
    last = len(steps) - 1
    if index >= last:                                       # reached the end: stop
        return last, False, gr.Timer(active=False), gr.Button(value="🔁 Replay")
    return index, gr.skip(), gr.skip(), gr.skip()


def set_speed(seconds):
    return gr.Timer(value=float(seconds))


def load_example():
    return EXAMPLE_TEXT, "### 📋 Example loaded. Now click **Sort my list with Merge Sort**."


def clear_list():
    return "", ""


def add_random_item(text):
    """Append one random (but sensible) item to the text box."""
    text = text or ""
    lines = [line for line in text.splitlines() if line.strip() != ""]
    if len(lines) >= MAX_ITEMS:
        return text, f"### ⚠️ The list already has the maximum of {MAX_ITEMS} items."

    used = set()
    for line in lines:
        used.add(line.split(",")[0].strip().lower())
    choices = [entry for entry in RANDOM_POOL if entry[0].lower() not in used]
    if choices:
        label, weight, fragility, priority = random.choice(choices)
    else:                                                   # every pool item is already used
        number = len(lines) + 1
        while f"mystery box {number}" in used:
            number += 1
        label = f"Mystery box {number}"
        weight = round(random.uniform(1, 25), 1)
        fragility = random.randint(1, 5)
        priority = random.randint(1, 5)

    new_line = f"{label}, {weight:g}, {fragility}, {priority}"
    new_text = (text.rstrip("\n") + "\n" if text.strip() != "" else "") + new_line
    return new_text, f"### ➕ Added **{label}**."


with gr.Blocks(title="Move-In Packing Priority - Merge Sort") as demo:
    gr.Markdown("# 📦 Move-In Packing Priority\n"
                "Decide which boxes to unpack first, and watch **Merge Sort** work it out step by step.")
    with gr.Accordion("How to use this app (read me first)", open=True):
        gr.Markdown(HOW_TO)

    # Values that must survive between button clicks.
    steps_state = gr.State(None)        # list of recorded steps
    items_state = gr.State(None)        # list of item dicts (index == id)
    playing_state = gr.State(False)     # is the animation playing right now?
    timer = gr.Timer(value=0.8, active=False)

    with gr.Row():
        with gr.Column(scale=2):
            items_box = gr.Textbox(
                label="Your items (one per line: label, weight_kg, fragility, priority)",
                placeholder="Laptop bag, 3, 5, 5\nBooks, 20, 1, 1",
                lines=12)
            with gr.Row():
                example_btn = gr.Button("Load example list")
                random_btn = gr.Button("Add random item")
                clear_btn = gr.Button("Clear list")
            sort_btn = gr.Button("Sort my list with Merge Sort", variant="primary")
            gr.Markdown(SCORE_RULE)

        with gr.Column(scale=3):
            status = gr.Markdown("")
            viz = gr.HTML(PLACEHOLDER_HTML)
            with gr.Row():
                prev_btn = gr.Button("⏮ Previous step")
                play_btn = gr.Button("▶ Play")
                next_btn = gr.Button("⏭ Next step")
            step_slider = gr.Slider(minimum=0, maximum=1, value=0, step=1,
                                    label="Step", interactive=False)
            speed_slider = gr.Slider(minimum=0.2, maximum=2.0, value=0.8, step=0.1,
                                     label="Seconds per step (lower = faster)")

    gr.Markdown("## Final order")
    results = gr.Dataframe(headers=TABLE_HEADERS, value=[], interactive=False, wrap=True,
                           label="Highest score is unpacked first. Load the truck in the opposite order.")

    # ---- wiring: which function runs when ----
    sort_btn.click(on_sort, items_box,
                   [status, viz, results, steps_state, items_state,
                    step_slider, playing_state, timer, play_btn])
    step_slider.change(show_step, [step_slider, steps_state, items_state], viz)
    prev_btn.click(step_back, step_slider, [step_slider, playing_state, timer, play_btn])
    next_btn.click(step_forward, [step_slider, steps_state],
                   [step_slider, playing_state, timer, play_btn])
    play_btn.click(on_play_pause, [step_slider, steps_state, playing_state],
                   [step_slider, playing_state, timer, play_btn])
    timer.tick(on_tick, [step_slider, steps_state],
               [step_slider, playing_state, timer, play_btn])
    speed_slider.change(set_speed, speed_slider, timer)
    example_btn.click(load_example, None, [items_box, status])
    random_btn.click(add_random_item, items_box, [items_box, status])
    clear_btn.click(clear_list, None, [items_box, status])


if __name__ == "__main__":
    # Render tells us which port to use through the PORT environment variable.
    port = int(os.environ.get("PORT", 7860))
    demo.launch(server_name="0.0.0.0", server_port=port, css=APP_CSS)
