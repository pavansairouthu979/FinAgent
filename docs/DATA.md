# Data and models

| Input | Processing and boundary |
|---|---|
| [Banking77 by PolyAI](https://github.com/PolyAI-LDN/task-specific-datasets/tree/master/banking_data) | CC BY 4.0. Original utterances and intent labels. Drop empty fields and normalized duplicates, retaining official test precedence. Case and punctuation normalization is used for deduplication. Split remaining training examples with stratification and seed 17. No synthetic cases enter classifier training. |
| [Consumer Financial Protection Bureau](https://www.consumerfinance.gov/data-research/consumer-complaints/) | Original 10,000-record sample. The preserved pipeline uses issue labels if narratives are missing. Its product-routing results are reported separately. It supplies no intent supervision to the chatbot. The live archive can change. |
| [PaySim by Edgar Alonso Lopez-Rojas](https://www.kaggle.com/datasets/ealaxi/paysim1) | First twelve simulated records copied from the local FraudGraph PaySim CSV. We use the amount, destination and transaction type. Currency, timestamps, status and settlement IDs are demonstration fields. Fraud labels are excluded from inference. See the dataset page for reuse conditions. |
| Simulated fixtures | Ten fixed examples per account. Dates are relative to account creation. Amounts are integer paise. Seven test descriptions are authored separately and run through the actual graph. |
| [Stripe refunds](https://docs.stripe.com/refunds) and [disputes](https://docs.stripe.com/disputes) | Markdown snapshots are split into paragraphs and filtered for plain explanatory text. Search the 50 indexed passages under Policies as staff. Section IDs link to source metadata. Review live provider terms before relying on them. |
| FinAgent demo | Eight fictional support sections. Only this index is used for simulated cases. No provider rules are applied to fictional accounts. |
| [MiniLM](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) and [SmolLM2](https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct) | Frozen pretrained weights under Apache 2.0. Local CPU inference. No LLM fine-tuning. See Apache-2.0.txt. |

## Refresh deliberately

Back up data before rebuilding. From the repository root run `python banking.py` to rebuild both Banking77 classifiers and confusion matrices. Run `python build_vector_store.py` to encode policies, reusing downloaded files. Run `python benchmark.py` against a fresh demo account to update workflow.json. Use --seed to also create tickets. The seven-case fixture assumes original payment states. Restart the server to reload cached models. The original download_dataset.py, preprocess.py, train.py and evaluate.py sequence is specific to CFPB. Run notebooks in numerical order after setup.

The optional FRAUDGRAPH_MODEL path must reference a trusted, matching FraudGraph PaySim checkpoint. It is disabled by default. The adapter uses source features and the last five prior transfers to the same destination. It cannot score arbitrary customer payments.
