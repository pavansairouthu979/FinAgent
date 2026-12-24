# Implementation checklist

- [x] 01 Inspect the original app and preserve local backup in ../FinAgent-original
- [x] 02 Build React UI and Python API, configure both SQL databases
- [x] 03 Train two intent classifiers, save metrics, matrices and separate CFPB results
- [x] 04 Execute all five notebooks with outputs
- [x] 05 Session login, registration, role checks
- [x] 06 Customer overview, profile, notifications, records and cases
- [x] 07 Simulated payments with a twelve-row PaySim sample
- [x] 08 Trained intent inference with transparent routing rules
- [x] 09 Conditional investigation graph with seven roles and scoped tools
- [x] 10 Provider-specific FAISS indexes
- [x] 11 Case-linked conversation, follow-up and escalation
- [x] 12 PDF, PNG and JPEG field comparisons
- [x] 13 Case lifecycle, assignment and events
- [x] 14 Analyst charts, review controls, reports and audit access
- [x] 15 Measured regression checks and evaluation view
- [x] 16 Responsive light and dark interfaces
- [x] 17 Exercise seven examples against simulated records
- [x] 18 Role isolation, upload checks and protected refund decision
- [x] 19 Run pytest and Playwright against SQLite
- [x] 20 Document and start native API, UI and private preview

## Scope still open
- [ ] Optional GPU DistilBERT run
- [ ] PostgreSQL container and Windows runtime tests
- [ ] Independent testing of free-text claims beyond the five-field proxy
- [ ] Production security, scale and compliance review
