# Data sources

| Source | What is used | Licence | In this repo |
|---|---|---|---|
| Marcel Parciak and others, [Annotated Benchmark of Real-World Data for Approximate Functional Dependency Discovery](https://zenodo.org/records/8098909) | `ground_truth.csv` and seven tables | The record's licence field reads "cc-by-4.0" (https://zenodo.org/api/records/8098909) | No. Only column names, counts and scores, in `study/` and `src/rulefind/data/results.json` |

- Fetched on 2026-12-31 through Zenodo's file links, one at a time, with a generic client name (`scripts/fetch.py`). The files go into `data/`, which is not part of this repo.
- The record collects older public tables. Its page names their sources: the UCI repository for `adult`, and the data collection of Birnick and others, "Hitting set enumeration with partial information for unique column combination discovery" (PVLDB 13, 2020) for `hospital`, `tax` and the `t_biocase` tables. I did not check the terms of each older source, which is one reason why no table is copied here.
- Three tables of the record are not used, because they are about real people: `dblp10k` (authors), `claims` (claims by travellers) and `t_biocase_gathering_agent` (collectors). `adult` is a census extract without names. The `tax` table is generated, and its people are not real.
- `src/rulefind/data/sales.csv` is made up by `scripts/make_example.py`.
