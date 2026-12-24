# letitrun

**Is this AI good enough to act without a human check?** Give it past cases and two costs, and it answers *let it run*, *not yet* or *keep the human*.

"It got all 20 right" is weak evidence. After 20 correct cases out of 20, the true error rate could still be nearly 14%. letitrun does that arithmetic before you remove the human.

```
$ letitrun examples/support_cases.csv --review-cost 4 --error-cost 80 --by category

address change
  LET IT RUN when confidence is 0.51 or higher. Send the rest to a human.
  Test cases: 450, handled alone: 449, wrong: 7
  Error rate: 1.6% seen, could be as high as 2.9%. Break-even is 5.0%.

refund
  NOT YET. It looks good at confidence 0.98 or higher, but the evidence is too thin.
  At this error rate, about 59 automated test cases would settle it.
```

That is part of the real output. The example data is invented.

## Try it in your browser

The [`docs`](docs) folder holds a page that does the same test with no installation. Your file is read in the browser and is not uploaded.

![The page judging three kinds of support case](docs/screenshot.png)

## Install

You need Python 3.10 or newer. Open a terminal and run:

```bash
python3 -m pip install "git+https://github.com/vjalr/letitrun"
```

There are no other packages to install. If your shell cannot find `letitrun`, use `python3 -m letitrun` in its place.

## Your file

A CSV with one row per past case.

| Column | Meaning |
| --- | --- |
| `confidence` | the AI's confidence, from 0 to 1 |
| `ai` and `final` | what the AI said, and the right answer |
| `correct` | yes or no, in place of `ai` and `final` |

Any other column can be used with `--by` to judge each group separately. Add `--human-error 0.02` if people are wrong 2% of the time, and `--json` for output that another program can read.

## How it decides

1. The cases are shuffled and split in two.
2. On the first half, it finds the confidence level that would have cost least.
3. On the second half, which had no part in that choice, it counts the AI's errors.
4. It takes the exact 95% upper bound on the error rate (Clopper-Pearson).
5. It says *let it run* only if the AI still beats the human at that upper bound.

One test simulates 400 AIs sitting exactly at break-even and checks that a go-ahead stays rare.

## Limits

- Past cases must look like future ones. If your customers or the model change, run it again.
- `final` must be the true answer. If reviewers simply accept what the AI said, the result will look too good.
- Every mistake has the same cost. Use `--by` where some kinds are worse.
- With `--by`, each group has its own 5% chance of a wrong go-ahead, so many groups mean more risk overall.
- It weighs money only. Decisions about people's rights, health or safety need more than this.

## Related work

Cost-based confidence thresholds are a known method. [ai-customer-service-handoff](https://github.com/oruglicaalbin-create/ai-customer-service-handoff) studies the same question for a bank. letitrun's focus is refusing to say yes while the evidence is thin.

[askback](https://github.com/vjalr/askback) can write a file for letitrun to judge.

## Run the tests

```bash
git clone https://github.com/vjalr/letitrun
cd letitrun
python3 -m pip install . pytest
python3 -m pytest
```

MIT licensed.
