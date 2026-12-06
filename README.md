# BIDS-SQL

**A PostgreSQL index for BIDS neuroimaging datasets.**
BIDS-SQL walks a folder of [BIDS](https://bids.neuroimaging.io) datasets, checks which folders really are datasets, and writes their metadata, files, entities and participants into a relational schema you can query with SQL.

It started at the OHBM Hackathon and is the database layer behind [BIDS-Eye](https://github.com/paul188/BIDS-Eye), a plain-language search engine over OpenNeuro.

## What it does

The pipeline (`input_pipeline.py`) runs in five steps:

1. **Discover**: finds dataset roots in a folder tree, including nested `derivatives/`, using pybids' own detection logic.
2. **Check**: runs each candidate against a set of discovery rules (`rules.py`): a valid `dataset_description.json` with `Name` and `BIDSVersion`, `sub-*` folders, `participants.tsv`, a README, and so on.
3. **Index**: upserts one row per dataset (description, authors, license, DOI, raw or derivative, parent dataset), one row per file (BIDS entities, sidecar metadata with inheritance resolved by pybids), and one row per participant from `participants.tsv` (age in years, sex, handedness, diagnosis, plus any other columns).
4. **Validate** (optional): runs the official `bids-validator` on each dataset.
5. **Store**: writes the validation status, errors, warnings and validator version back to the dataset row.

pybids is used read-only, for entity extraction and sidecar resolution. Nothing is written to its SQLite cache.

## Schema

| Table | Holds |
|---|---|
| `bids_datasets` | One row per dataset: description, name, BIDS version, raw/derivative type, parent link, source (local or remote), accession ID, authors, license, DOI, validation results |
| `bids_objects` | One row per file, with first-class columns for `subject`, `session`, `task`, `run`, `suffix`, `datatype` and `extension`, and all other entities and metadata as JSON. Images, tabular files and JSON sidecars are mapped to subclasses. |
| `object_associations` | Links between files, such as an image and its sidecar |
| `bids_participants` | One row per participant: `participant_id`, age, sex, handedness, diagnosis, and remaining columns in `extra` |

Applications can add their own columns to these tables without changing BIDS-SQL (for example a full-text search vector). See `db/extensions.py`.

## Quick start (Docker)

```bash
cp .env.example .env          # set the DB credentials and BIDS_DATA_PATH
docker compose up -d postgres
docker compose run --rm bids-sql index /data                 # index and validate
docker compose run --rm bids-sql index /data --no-validate   # index only (faster)
docker compose run --rm bids-sql rules                       # show the discovery rules
```

`BIDS_DATA_PATH` is mounted read-only at `/data`. The validator runs as a separate `bids/validator` container.

## Local install

```bash
pip install -e .              # Python 3.11+
cp .env.example .env          # point METADATA_DB_* at your PostgreSQL
python cli.py index /path/to/bids/folder
```

To use it as a library from another project, install it as a dependency and import `run_pipeline` from `input_pipeline` and the models from `db.models`.

## Tests

```bash
pytest tests
```

## Stack

Python · SQLAlchemy 2 (async) · asyncpg · PostgreSQL 16 · pybids · bids-validator · Docker

## License

No license has been chosen yet.
