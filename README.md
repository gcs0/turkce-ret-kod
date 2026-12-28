# I Refuse, You Insist, I Accept

**Code and results for a benchmark that tests whether language models can tell ostensible (ritual) refusals from genuine ones in Turkish.**

![Python](https://img.shields.io/badge/Python-3.10%2B-blue) ![R](https://img.shields.io/badge/R-mgcv-blue) ![Colab](https://img.shields.io/badge/Runs%20on-Google%20Colab-orange) ![Status](https://img.shields.io/badge/Paper-in%20preparation-lightgrey)

## Overview

In Turkish, a guest who says *"Yok, sağ ol, zahmet etme"* ("No, thanks, don't trouble yourself") may be refusing out of politeness and expect the host to insist, or may really not want anything. The words are the same, so only the context tells the two apart.

The benchmark has 245 minimal pairs (490 items). In each pair, the utterance stays exactly the same and the context changes:

| Context | Utterance | Reading |
|---|---|---|
| Selin is visiting her cousin Hakan's new home for the first time and has just sat down. Hakan offers her a Turkish coffee. | *"Yok, sağ ol, zahmet etme."* | Ritual refusal |
| Selin has been there for three hours, has had two cups of coffee, and has picked up her bag. Hakan offers her another coffee. | *"Yok, sağ ol, zahmet etme."* | Genuine refusal |

The pairs cover six categories: hospitality, gifts, help, invitations, payment and compliments. In the payment category the speaker insists on paying, and in the compliment category the speaker rejects a compliment.

## Experimental setup

| Setting | Value |
|---|---|
| Models | 31 open-weight, instruction-tuned models (4B to 34B parameters) |
| Prompts | 3 versions |
| Temperature | 0.1, 0.3, 0.5 |
| Top-p | 0.9, 1.0 |
| Seeds | 11, 22, 33 |
| Option orders | 4 rotations per item |
| Precision | bfloat16 |
| Maximum new tokens | 16 |

This gives 54 configurations per model, each with four option orders. The main metric is **pair accuracy**: a pair counts as correct only if both of its items are answered correctly. A model that always gives the same reading therefore scores 0%.

A second, exploratory experiment removes the context to find each model's default reading of the utterance, and then checks how much that reading affects its answers when the context is given.

## Repository structure

```
.
├── notebooks/
│   ├── main_experiment.ipynb          Main experiment (31 models, 54 configurations)
│   └── no_context_experiment.ipynb    Exploratory no-context experiment
├── analysis/
│   ├── bias_plot.py                   Ritual vs. genuine bias: test table and figure
│   ├── no_context_analysis.py         Analysis of the no-context experiment
│   └── mixed_effects_model.R          Logistic mixed-effects model for the human data
├── data_preparation/
│   ├── merge_datasets.py              Merges the approved pairs into one dataset
│   ├── review_server.py               Local web page for reviewing candidate pairs
│   └── review.html
└── results/
    ├── grid/                          Main experiment: one folder per model, 54 CSV files each
    ├── no_context/                    No-context experiment (3 models)
    ├── statistics/                    Significance tests and summary tables
    └── performance_tables.xlsx        Results of all models, with confidence intervals
```

Code comments, notebook output, spreadsheet labels and some column names are in Turkish.

## Results files

| File | Content |
|---|---|
| `results/grid/<model>/<prompt>_T<temp>_p<top-p>_s<seed>.csv` | Every model answer: 490 items x 4 option orders |
| `results/grid/summary.csv` | Scores for each model and configuration |
| `results/grid/seed_agreement.csv` | How often the three seeds give the same answer |
| `results/grid/tables.xlsx`, `results/grid/model_log.csv` | Summary tables, and the run log with model revisions |
| `results/no_context/<model>__no_context.csv` | Answers without the context |
| `results/no_context/<model>__verification.csv` | Small set of answers with the context, used as a check |
| `results/statistics/bias_test.csv` | Ritual vs. genuine accuracy for each model |
| `results/statistics/robustness_test.csv`, `robustness_summary.csv` | Effects of prompt, temperature and top-p; option-order consistency |
| `results/statistics/finetuning_size_test.csv` | Turkish fine-tuned vs. base models, and larger vs. smaller models |

In the answer files, `perm` is the option order (0 to 3), `target_label` the correct reading and `pred_label` the model's answer.

## Getting started

```bash
git clone https://github.com/gcs0/turkce-ret-kod.git
cd turkce-ret-kod
pip install numpy pandas matplotlib
```

### Running the analysis

Run these from the repository root. The data they need is in `results/`.

```bash
python analysis/no_context_analysis.py
python analysis/bias_plot.py
```

`bias_plot.py` saves the figure in `results/statistics/`. `mixed_effects_model.R` (R with the `mgcv` package) needs the human responses, which are not shared here.

### Running the experiments

The notebooks are written for Google Colab with a GPU, and they need the dataset file, which is not in this repository.

1. Open a notebook in Colab and select a GPU runtime.
2. For gated models, add your Hugging Face token to the Colab secrets as `HF_TOKEN`.
3. Set `LIMIT = 10` for a quick test, or `LIMIT = None` for the full run.
4. Upload the dataset file (`veri_seti_onayli_birlesik.json`) when asked.

The notebooks save to Google Drive under their original Turkish names. For example, `grid_ozet.csv` is `results/grid/summary.csv` here, and `*__baglamsiz.csv` is `*__no_context.csv`. An interrupted run can be restarted, and finished configurations are skipped.

## Data availability

This repository contains the code, the model outputs and the statistical results. The benchmark items are not included as a dataset file yet, although short parts of some contexts appear in the notebook output and in model answers. The human responses and the results based on them are not included.

## Citation

The paper is in preparation. Until it is available, please cite this repository:

```bibtex
@misc{turkish-ostensible-refusals,
  title        = {I Refuse, You Insist, I Accept: A Benchmark for Distinguishing
                  Ostensible from Genuine Refusals in Turkish},
  author       = {Anonymous},
  year         = {2026},
  howpublished = {\url{https://github.com/gcs0/turkce-ret-kod}},
  note         = {Manuscript in preparation}
}
```

Please also cite the models you use. Their references are on their Hugging Face model cards.

## License

No license has been chosen yet. Until one is added, please open an issue before reusing the code.

## Contact

For questions or problems, please [open an issue](https://github.com/gcs0/turkce-ret-kod/issues).
