# Evaluation report

## Intent classification

Banking77 has 77 intents. The deduplicated split has 8,454 training, 1,493 validation and 3,076 test examples. We fit a logistic regression classifier on each training representation and selected MiniLM by validation macro F1. Precision, recall and F1 are macro averages. The frozen encoder did not train on the project labels. CPU-only execution ruled out the optional DistilBERT experiment.

| Model | Validation F1 | Test accuracy | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|
| TF-IDF, unigrams and bigrams | 88.29% | 88.65% | 89.34% | 88.65% | 88.73% |
| MiniLM embeddings | 91.49% | 92.62% | 92.93% | 92.62% | 92.62% |

The four .npy confusion matrices use sorted intent names, true rows and predicted columns. See bank_metrics.json and notebook 04. Banking77 accuracy does not measure end-to-end dispute resolution.

## Graph checks

The seven examples were used for development and regression testing. They cannot estimate production accuracy. The final route combines model inference, language rules, retrieval and ledger checks. See workflow.json for individual measurements.

| Check | Result | Interpretation |
|---|---:|---|
| Retrieval recall@2 | 85.71% | Six of seven raw complaint searches found the expected policy |
| Precision@2 | 42.86% | Six relevant slots out of fourteen with one labeled section per query |
| Citation match | 85.71% | Six expected section IDs. The vague complaint lacked a citation and escalated. |
| Field coverage | 100% | 35 required payment fields appeared in the replies |
| Unsupported field proxy | 0% | Complement of field coverage. Extra unsupported claims and free-text entailment were not assessed. |
| Routing completion | 7/7 | Expected category and ticket status |
| Tool path | 7/7 | Correct payment ID and policy step in the trace. Does not guarantee a policy match. |
| Escalation agreement | 7/7 | Expected escalation vs other states |
| Mean latency | 7.418 s | Includes first model load of 49.064 s. Median 0.652 s. Excludes upload parsing. |

## Separate CFPB baseline

The saved experiment has 7,238 training rows and 2,762 test rows with zero training narratives. Product classification from structured issue features reached 97.68% accuracy and 50.27% macro F1. The gap cautions against relying on accuracy alone. Neither value is evidence of natural-language understanding.

## Verification

Five pytest tests passed, with four dependency warnings. The lifecycle test covers all seven routes, isolation, masking internal notes, approval, repeat prevention and persisted balances. Chromium exercised sign-in, payment selection, a new ticket, follow-up, staff assignment, approval, evaluation and a 390px viewport width check. Tests use separate databases. The native SQLite path was exercised. The PostgreSQL Compose configuration was validated without running the stack.

## Calibrated ensemble

The MiniLM and TF-IDF probability distributions were temperature-scaled separately on the original validation split. Constrained minimization of validation log loss assigned 83.05% weight to MiniLM and 16.95% to TF-IDF. On 3,076 held-out questions the vote reached 93.47% accuracy, 93.70% macro precision, 93.47% macro recall and 93.45% macro F1. Validation macro F1 was 91.87%. See [metrics](ensemble/metrics.json), confusion matrices under ensemble/ and checkpoints/vote.json. The original test set has been used in multiple experiments. A fresh independent evaluation is needed for claims about deployment accuracy.

The GPU options in notebook 06 have no published full training results yet. They are excluded from this comparison.
