# Move-In Packing Priority: a Merge Sort Visualizer

CISC 121 Final Project. A Gradio app that sorts a moving-day packing list with a hand-written **Merge Sort** and animates every split, comparison and merge.

> **Before you submit:** search this file for `TODO` and fill in each one (links, screenshot, name, AI-use statement).

---

## Chosen Problem

**Move-In Packing Priority (problem 4).** Given a list of items (label, weight, fragility, priority), the app gives each item one *priority score*, sorts the items by that score, and shows the order in which to unpack them. Loading the truck is the same order in reverse.

**The single priority score rule**

```
score = 10 × priority + 1.5 × fragility − (weight in kg, capped at 30) ÷ 10
```

| Field | Allowed values | Meaning |
|---|---|---|
| `priority` | whole number 1–5 | 1 = can wait, 5 = needed on day one |
| `fragility` | whole number 1–5 | 1 = sturdy, 5 = very fragile |
| `weight` | number > 0 and ≤ 1000 (kg) | heavier items are slightly harder to deal with early |

The **highest score is unpacked first**.

*Why this rule?* Priority sets the tier: one priority level is worth 10 points, while fragility and weight together can move an item by at most 9 points, so they never jump an item into another tier. Inside a tier, fragile items come out sooner (so they are not left in a box to get damaged) and heavy items come out slightly later. This also matches how a truck is loaded: heavy, sturdy things go in first (bottom/back), fragile and urgent things go in last (top/door).

*Worked example:* Laptop bag (3 kg, fragility 5, priority 5) → 50 + 7.5 − 0.3 = **57.2**. Books (20 kg, fragility 1, priority 1) → 10 + 1.5 − 2 = **9.5**. The laptop bag is unpacked first.

The constants are at the top of `app.py` (`PRIORITY_POINTS`, `FRAGILITY_POINTS`, `WEIGHT_CAP_KG`, `WEIGHT_DIVISOR`) so the rule is easy to change.

---

## Chosen Algorithm

**Merge Sort** (top-down, recursive, sorting by score from highest to lowest). I wrote it myself in `app.py`. It does not use `sorted()`, `list.sort()`, `min()`, `max()` or `x in list` anywhere in the sorting code. `sorted()` appears only in `test_app.py` to check the answers.

### Why it fits this problem and dataset

- **It is the easier of the two options to show to a non-expert.** Merge Sort has two clear phases: split the list in half until each piece is one item, then merge pieces back together by comparing their front items. Quick Sort needs pivot choices and swaps in the middle of the list, which are harder to animate clearly.
- **Predictable speed.** Merge Sort takes O(n log n) comparisons in the best, average and worst case. Quick Sort can degrade to O(n²) with an unlucky pivot, and a packing list may well already be partly sorted.
- **It is stable.** Items with equal scores keep the order the user typed them. For a packing list this means ties are resolved predictably instead of randomly. The app uses `>=` in the comparison so that, on a tie, the left (earlier) item goes first.
- **Small, simple data.** The list has at most 15 items, so the extra O(n) memory Merge Sort uses is irrelevant.

### Assumptions and preconditions (and how the app enforces them)

| Requirement | Why it matters | How the app handles it |
|---|---|---|
| Every item has a real, finite number as its score | Comparing with `>=` is meaningless for `nan` | Weight, fragility and priority are validated (`nan`/`inf` rejected, ranges checked), so scores are always finite |
| List is not empty | Nothing to sort | Clear error message |
| List is small enough to animate | A huge list gives a hundreds-step animation nobody can follow | Maximum of 15 items, with an error message if exceeded |
| Labels are unique | Two identical labels would be impossible to tell apart in the animation | Duplicate labels (any capitalisation) are rejected with the line number |
| **The data does NOT need to be sorted beforehand** | Unlike binary search, Merge Sort has no ordering precondition on its input | Nothing to enforce |
| Inside `merge()`, both runs must already be sorted | The merge only works on sorted runs | Guaranteed by the recursion: both halves are fully sorted before `merge()` is called (and the unit tests check the final result on 300+ random lists) |

### What the user sees during the simulation

Every step shows a text banner explaining what is happening, a bar chart of the whole list (bar height = score), and a "workspace" of cards under the chart.

| Highlight | Meaning |
|---|---|
| Blue bars / cards | The **left** half (or left run) being worked on |
| Orange bars / cards | The **right** half (or right run) being worked on |
| Green bars / cards | Items that are **merged and in order** |
| Purple ring on a card | The **front item** of a run: the next one to be compared |
| Yellow ring on a card | The item that **just won** the comparison and was placed |
| Faded bars | Items **not involved** in this step |
| Grey bars (first step) | The list exactly as typed, before sorting |

The five kinds of step are **Start**, **Split** (a range is cut in half), **Compare and place** (two front items are compared and the higher score moves to the merged list), **Merge finished** (one run ran out, so the rest of the other run is copied over and the range is now sorted) and **Finished**.

---

## Demo

**TODO: add a screenshot or GIF of a run from your deployed app, save it as `docs/demo.png`, and keep the line below.**

![Demo screenshot of the app mid-sort](docs/demo.png)

**Example run (4 items), copied from the app's step banners:**

Input:
```
Books, 20, 1, 1
Kitchen plates, 8, 5, 4
Phone chargers, 0.5, 2, 5
Toolbox, 12, 1, 2
```
Scores: Books 9.5, Kitchen plates 46.7, Phone chargers 52.95, Toolbox 20.3.

| Step | Type | What the banner says |
|---|---|---|
| 1 | Start | Your list in typed order |
| 2 | Split | Positions 1-4 are cut into positions 1-2 and 3-4 |
| 3 | Split | Positions 1-2 are cut into position 1 and position 2 |
| 4 | Compare | Books (9.5) against Kitchen plates (46.7): Kitchen plates moves to the merged list |
| 5 | Merge finished | The right run is empty, so Books is copied over. Positions 1-2 are sorted |
| 6 | Split | Positions 3-4 are cut into position 3 and position 4 |
| 7 | Compare | Phone chargers (52.95) against Toolbox (20.3): Phone chargers moves over |
| 8 | Merge finished | Toolbox is copied over. Positions 3-4 are sorted |
| 9-11 | Compare ×3 | Merge `[Kitchen plates, Books]` with `[Phone chargers, Toolbox]` |
| 12 | Merge finished | Books is copied over. Positions 1-4 are sorted |
| 13 | Finished | **Phone chargers → Kitchen plates → Toolbox → Books**, using 5 comparisons |

The built-in **Load example list** button loads a 12-item list that sorts in 55 steps with 31 comparisons.

---

## Problem Breakdown & Computational Thinking

### Flowchart: the whole app (input → process → output)

```mermaid
flowchart TD
    A([User types items or clicks Load example]) --> B[Click Sort my list with Merge Sort]
    B --> C{Is the input valid?}
    C -- No --> D[Show error messages with line numbers] --> A
    C -- Yes --> E[Compute a priority score for every item]
    E --> F["Run Merge Sort, highest score first, recording every split, compare and merge as a step"]
    F --> G[Animation plays automatically, one step at a time]
    G --> H[User can pause, go back or forward, drag the step slider or change the speed]
    F --> I[Show the summary and the final table: unpack order and truck-loading order]
```

### Flowchart: Merge Sort itself

```mermaid
flowchart TD
    S(["merge_sort(lo, hi)"]) --> Q{"lo >= hi ?"}
    Q -- Yes --> R(["Return: 0 or 1 item is already sorted"])
    Q -- No --> M["mid = (lo + hi) // 2 and record a SPLIT step"]
    M --> L["merge_sort(lo, mid)"] --> RR["merge_sort(mid + 1, hi)"] --> G["merge(lo, mid, hi)"]
    G --> W{"Both runs still have items?"}
    W -- Yes --> C["Compare the two front items, move the higher score to the output, record a COMPARE step"] --> W
    W -- No --> X["Copy the rest of the other run, write the result back, record a MERGED step"] --> Z(["Return"])
```

### The four pillars

**Decomposition** (the smaller steps):
1. Read the text box and split it into lines and fields.
2. Validate every field and collect friendly error messages.
3. Turn each valid line into an item and compute its priority score.
4. Recursively split the list in half until each piece has one item.
5. Merge two sorted runs by repeatedly comparing their front items.
6. Record a snapshot (a "step") after every split, comparison and finished merge.
7. Draw one step as HTML (banner, bars, cards).
8. Provide controls (play, pause, previous, next, slider, speed) and show the final table with an explanation.

**Pattern recognition** (what repeats):
- Every level of the recursion does the same thing: *split, sort the left half, sort the right half, merge*.
- Every merge repeats the same loop: *compare the two front items, move the better one to the output, advance that run's pointer*, until one run is empty, then copy the rest of the other run.
- The list is halved at each level, so there are about log₂(n) levels, and each level does at most n comparisons. That is where O(n log n) comes from.
- In the animation, the same colour always means the same thing (blue = left, orange = right, green = merged).

**Abstraction** (what is shown vs hidden):

| Shown to the user | Hidden from the user |
|---|---|
| Item labels, scores and (on cards) priority, fragility and weight | Index arithmetic (`lo`, `mid`, `hi`, `i`, `j`) |
| Which range is being split or merged (as 1-based positions) | The recursion call stack |
| The two items being compared and which one wins, with the reason | Temporary list copies and Python object details |
| The merged list growing, and the whole list as bars | Base-case calls on single items (they do nothing, so no step is shown) |
| A plain-language summary and a final table | The raw step data structure |

**Algorithm design** (input → processing → output, including the GUI):
- **Input:** a multi-line text box, one item per line as `label, weight_kg, fragility, priority`. Buttons: *Load example list*, *Add random item*, *Clear list*, *Sort my list with Merge Sort*.
- **Data types:** each item is a Python `dict` `{"id": int, "label": str, "weight": float, "fragility": int, "priority": int, "score": float}`. The list being sorted is a Python `list` of these dicts. Each recorded step is also a `dict` (`kind`, `message`, `order`, `lo`, `mid`, `hi`, `left`, `right`, `out`, `picked`).
- **Processing:** `parse_items()` validates → `priority_score()` → `merge_sort_with_steps()` sorts and records steps.
- **Output:** `render_frame()` draws the current step, a slider/timer move between steps, a Markdown summary explains the result, and a table lists *Unpack order* and *Load-truck order* with each item's inputs and score.

---

## Steps to Run (local) + requirements.txt

Requires **Python 3.10 or newer**.

```bash
# 1. Get the code
git clone <TODO: your GitHub repo URL>
cd <your-repo-folder>

# 2. (Recommended) create a virtual environment
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# 3. Install the dependency listed in requirements.txt
pip install -r requirements.txt

# 4. Start the app
python app.py
```

Then open <http://localhost:7860> in a browser.

To run the tests: `python test_app.py` (or `python -m unittest -v`).

**requirements.txt**
```
gradio==6.33.0
```

**Files**

| File | Purpose |
|---|---|
| `app.py` | The whole app: validation, Merge Sort, rendering, Gradio UI |
| `requirements.txt` | Python dependencies (Gradio) |
| `test_app.py` | 37 automated tests |
| `README.md` | This document |
| `docs/demo.png` | Screenshot used in the Demo section (TODO) |

---

## Render Link

**Live app:** TODO: paste your Render URL here, e.g. `https://your-app-name.onrender.com`
**GitHub repo:** TODO: paste your GitHub URL here

How it was deployed (Render → New → **Web Service** → connect the GitHub repo):

| Setting | Value |
|---|---|
| Runtime / Language | Python 3 |
| Build Command | `pip install -r requirements.txt` |
| Start Command | `python app.py` |
| Instance type | Free |

`app.py` already reads the `PORT` environment variable that Render provides and listens on `0.0.0.0`, so no extra configuration is needed. If the build fails on an unsupported Python version, add the environment variable `PYTHON_VERSION` = `3.12.3` in Render's settings. *Note:* free Render instances go to sleep when idle, so the first load after a break can take up to a minute.

---

## Testing

All tests are in `test_app.py` and pass (`Ran 37 tests ... OK`). `sorted()` is used there only to compute the expected answer.

### What I tried (expected vs actual)

| # | Test | Input | Expected | Actual | Result |
|---|---|---|---|---|---|
| 1 | Typical list (12 items, scrambled) | *Load example list* | Laptop bag first, Books last | Laptop bag 57.2 … Books 9.5. 31 comparisons, 55 steps | ✅ |
| 2 | Small list (4 items) | Books, Kitchen plates, Phone chargers, Toolbox | Phone chargers, Kitchen plates, Toolbox, Books | Same, 5 comparisons | ✅ |
| 3 | **Edge:** one item | `Lamp, 2, 3, 2` | Nothing to reorder, 0 comparisons | `['Lamp']`, 0 comparisons, message "Only one item" | ✅ |
| 4 | **Edge:** all scores equal | A, B, C with identical values | Original order kept (stable) | `['A', 'B', 'C']` | ✅ |
| 5 | **Edge:** already in best order | A (priority 5), B (4), C (3) | Unchanged | `['A', 'B', 'C']` | ✅ |
| 6 | **Edge:** completely reversed | A (priority 1), B (2), C (3) | C, B, A | `['C', 'B', 'A']` | ✅ |
| 7 | **Edge:** exactly 15 items | 15 valid lines | Accepted | Accepted | ✅ |
| 8 | **Edge:** 16 items | 16 valid lines | Error about the maximum | "There are 16 items but the maximum is 15 …" | ✅ |
| 9 | **Edge:** empty text box | *(nothing)* | Helpful error | "The list is empty. Type at least one item, or click 'Load example list'." | ✅ |
| 10 | Wrong number of fields | `Lamp, 2, 2` | Error with line number | "Line 1: expected 4 values … but found 3." | ✅ |
| 11 | Non-numeric weight | `Lamp, heavy, 3, 2` | Error naming the bad value | `weight "heavy" is not a number (example: 2.5)` | ✅ |
| 12 | Negative weight | `Lamp, -3, 2, 2` | Error | "weight must be greater than 0 and at most 1000 kg." | ✅ |
| 13 | Fragility out of range | `Lamp, 2, 9, 2` | Error | `fragility "9" must be a whole number from 1 to 5.` | ✅ |
| 14 | Non-whole priority | `Lamp, 2, 2, 2.5` | Error | Rejected with a priority message | ✅ |
| 15 | `nan` / `inf` as weight | `Lamp, nan, 3, 2` | Error | Rejected | ✅ |
| 16 | Duplicate label (different case) | `Lamp …` then `lamp …` | Error on line 2 | `Line 2: "lamp" is already used (labels must be unique).` | ✅ |
| 17 | Several mistakes at once | 2 bad lines + 1 good line | Both errors listed with line numbers | Both listed | ✅ |
| 18 | Blank lines, `#` comments, extra spaces | `  Lamp ,  2.5 , 4 , 2  ` | Parsed normally | Weight read as 2.5 | ✅ |
| 19 | HTML in a label | `<script>alert(1)</script>, 2, 3, 2` | Shown as text, not run | Escaped in every step | ✅ |
| 20 | Correctness vs Python's `sorted()` | 300 random lists, 1–15 items | Identical order, ties stable | All 300 matched | ✅ |
| 21 | Input list not modified | `[3, 1, 2]` | Original untouched | Untouched | ✅ |
| 22 | Comparisons ≤ n·⌈log₂ n⌉ | n = 2, 5, 8, 15 | Within bound | Within bound | ✅ |
| 23 | Score rule: priority dominates | Worst case of tier p+1 vs best case of tier p | Higher tier always wins | True for every tier | ✅ |
| 24 | Whole app via Gradio's API (load → sort → 54 timer ticks → end) | Example list | Animation stops on the last step | Stopped at step 55, Play button restarts at step 1 | ✅ |
| 25 | Previous at step 1, Next at the last step | Slider at the ends | Stays in range | Stays at 1 / 55 | ✅ |

### Manual browser checks

**TODO: try these in your deployed app and tick them off.**

- [ ] Click *Load example list*, then *Sort*. The animation starts by itself
- [ ] *Pause*, *Next step*, *Previous step* and the step slider work
- [ ] The speed slider changes how fast the animation plays
- [ ] A typo in the list shows a red message and does not crash the page
- [ ] *Add random item* 15 times, then once more (the 16th is refused)
- [ ] The page is readable on a phone-sized window

---

## Author & Acknowledgment

**Author:** TODO: your name, student number, CISC 121 section

**Sources**
- Merge Sort and computational thinking: CISC 121 course notes and lectures.
- Gradio documentation: <https://www.gradio.app/docs>
- Python documentation (`unittest`, `html.escape`, `math.isfinite`): <https://docs.python.org/3/>
- Render documentation for Python web services: <https://render.com/docs>

**AI use**

TODO: edit this so it is accurate for what you did. Suggested wording:

> I used Claude (an AI assistant made by Anthropic) to help build this project. Claude produced first drafts of `app.py`, `test_app.py`, `requirements.txt` and this README from the assignment PDF, after I chose the problem (Move-In Packing Priority) and asked for the simpler of the two algorithms (Merge Sort). I then read through the code, ran the app and the tests, deployed it on Render, took the screenshots, and checked that I can explain every function. The Merge Sort in `app.py` contains no built-in sorting.
