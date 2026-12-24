"""The browser page must reach the same decision as the Python code."""
import json
import random
import shutil
import subprocess
from pathlib import Path

import pytest

from letitrun import Case, judge

CORE = Path(__file__).parent.parent / "docs" / "core.js"


@pytest.mark.skipif(not shutil.which("node"), reason="needs node")
def test_page_agrees_with_python():
    rng, jobs = random.Random(3), []
    for _ in range(150):
        rate = rng.choice([0, 0.01, 0.05, 0.3])
        half = lambda: [[round(rng.random(), 1), rng.random() >= rate] for _ in range(rng.randint(1, 300))]
        jobs.append([half(), half(), rng.uniform(1, 9), rng.uniform(10, 200), rng.choice([0, 0.02])])
    code = ("const L=require(process.argv[1]),c=a=>a.map(([confidence,correct])=>({confidence,correct}));"
            "const j=JSON.parse(require('fs').readFileSync(0));"
            "console.log(JSON.stringify(j.map(([a,b,r,w,h])=>L.judge(c(a),c(b),r,w,h))))")
    done = subprocess.run(["node", "-e", code, str(CORE)], input=json.dumps(jobs), capture_output=True, text=True, check=True)
    for (a, b, review, wrong, human), page in zip(jobs, json.loads(done.stdout)):
        r = judge([Case(*x) for x in a], [Case(*x) for x in b], review, wrong, human)
        assert (r.verdict, r.threshold, r.automated, r.errors) == (page["verdict"], page["threshold"], page["automated"], page["errors"])
        assert r.error_high == pytest.approx(page["high"], abs=1e-9)
