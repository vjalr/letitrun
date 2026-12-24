// The same decision as letitrun/core.py. tests/test_page.py checks that they agree.
(function (root) {
  const lg = [0, 0];
  const lgamma1 = n => { while (lg.length <= n) lg.push(lg[lg.length - 1] + Math.log(lg.length)); return lg[n]; }; // ln(n!)

  function cdf(k, n, p) {
    if (p <= 0) return 1;
    if (p >= 1) return k >= n ? 1 : 0;
    const a = Math.log(p), b = Math.log1p(-p), top = lgamma1(n);
    let sum = 0;
    for (let i = 0; i <= k; i++) sum += Math.exp(top - lgamma1(i) - lgamma1(n - i) + i * a + (n - i) * b);
    return Math.min(1, sum);
  }
  function upperError(errors, n) {
    if (n === 0 || errors >= n) return 1;
    let lo = errors / n, hi = 1;
    for (let i = 0; i < 50; i++) { const mid = (lo + hi) / 2; if (cdf(errors, n, mid) > 0.05) lo = mid; else hi = mid; }
    return hi;
  }
  function bestThreshold(cases, human, wrong) {
    const s = [...cases].sort((x, y) => y.confidence - x.confidence);
    let best = null, bestGain = 0, gain = 0;
    s.forEach((c, i) => {
      gain += human - (c.correct ? 0 : wrong);
      if ((i + 1 === s.length || s[i + 1].confidence !== c.confidence) && gain > bestGain) { best = c.confidence; bestGain = gain; }
    });
    return best;
  }
  function judge(first, test, review, wrong, humanError = 0) {
    const human = review + humanError * wrong, breakEven = human / wrong;
    const threshold = bestThreshold(first, human, wrong);
    const acted = threshold === null ? [] : test.filter(c => c.confidence >= threshold);
    const n = acted.length, errors = acted.filter(c => !c.correct).length, high = upperError(errors, n);
    const share = n / test.length, saving = share * (human - (n ? errors / n : 0) * wrong), low = share * (human - high * wrong);
    return { verdict: !n || saving <= 0 ? 'keep' : low > 0 ? 'run' : 'wait', threshold, cases: test.length, automated: n, errors, high, breakEven, saving, low };
  }
  function split(cases, seed = 1) {
    const s = [...cases];
    const next = () => { seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
    for (let i = s.length - 1; i > 0; i--) { const j = Math.floor(next() * (i + 1)); [s[i], s[j]] = [s[j], s[i]]; }
    const half = Math.floor(s.length / 2);
    return [s.slice(0, half), s.slice(half)];
  }
  function parse(text) {
    const rows = [[]]; let cell = '', quoted = false;
    text = text.replace(/^\uFEFF/, '').replace(/\r\n?/g, '\n');
    for (let i = 0; i < text.length; i++) {
      const c = text[i];
      if (quoted) { if (c !== '"') cell += c; else if (text[i + 1] === '"') { cell += c; i++; } else quoted = false; }
      else if (c === '"' && !cell) quoted = true;
      else if (c === ',') { rows.at(-1).push(cell); cell = ''; }
      else if (c === '\n') { rows.at(-1).push(cell); cell = ''; rows.push([]); }
      else cell += c;
    }
    rows.at(-1).push(cell);
    const [head, ...body] = rows, names = head.map(x => x.trim()), at = k => names.indexOf(k);
    if (at('confidence') < 0 || !(at('correct') >= 0 || (at('ai') >= 0 && at('final') >= 0))) throw Error("The file needs 'confidence' and either 'correct' or both 'ai' and 'final'.");
    const cases = [];
    body.forEach((r, i) => {
      if (r.length === 1 && !r[0].trim()) return;
      const get = k => (r[at(k)] || '').trim(), confidence = get('confidence') === '' ? NaN : Number(get('confidence'));
      if (!(confidence >= 0 && confidence <= 1)) throw Error(`Row ${i + 2}: confidence must be a number from 0 to 1.`);
      let correct;
      if (at('correct') >= 0) {
        const w = get('correct').toLowerCase(), yes = ['1', 'yes', 'true', 'y', 'correct'].includes(w);
        if (!yes && !['0', 'no', 'false', 'n', 'wrong'].includes(w)) throw Error(`Row ${i + 2}: 'correct' must be yes or no.`);
        correct = yes;
      } else {
        if (!get('ai') || !get('final')) throw Error(`Row ${i + 2}: 'ai' or 'final' is empty.`);
        correct = get('ai').toLowerCase() === get('final').toLowerCase();
      }
      const row = {}; names.forEach((k, j) => row[k] = (r[j] || '').trim());
      cases.push({ confidence, correct, row });
    });
    if (cases.length < 2) throw Error('The file needs at least two cases.');
    return { cases, columns: names.filter(k => k && !['confidence', 'ai', 'final', 'correct'].includes(k)) };
  }
  const api = { judge, upperError, split, parse };
  if (typeof module !== 'undefined') module.exports = api; else root.letitrun = api;
})(this);
