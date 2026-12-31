# Lost in the Range

**How forecast presentation shapes whether AI financial advice mentions cash-flow risk**

Aaryaman Chopra and Palash Desarda, independent researchers, USA

[Preprint on SSRN](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7817778) · [Paper (PDF)](docs/paper/paper.pdf) · [Results](RESULTS.md) · [Data guide](DATA.md)

We tested whether the way a cash-flow forecast is presented changes whether a language model's advice mentions the risk of running out of cash.

## Reproduce

Python 3.11+, no extra packages:

```
python analysis/analyze.py
```

[DATA.md](DATA.md) describes every file and which result it feeds.

## Citation

```bibtex
@misc{chopra2026lostintherange,
  title  = {Lost in the Range: How Forecast Presentation Shapes Whether AI Financial Advice Mentions Cash-Flow Risk},
  author = {Chopra, Aaryaman and Desarda, Palash},
  year   = {2026},
  note   = {Preprint, SSRN},
  url    = {https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7817778}
}
```

## Notes

An AI assistant (Claude, Anthropic) wrote the data-collection and analysis scripts and assisted in preparing the paper, including its LaTeX formatting.

Code: [MIT](LICENSE). Data, paper and documents: [CC BY 4.0](LICENSE-DATA.md).
