# Customer Sale Experiment

[![Python](https://img.shields.io/badge/Python-3.13%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![SQLite](https://img.shields.io/badge/SQLite-3-003B57?logo=sqlite&logoColor=white)](https://www.sqlite.org/)
[![uv](https://img.shields.io/badge/uv-package%20manager-5C4EE5)](https://docs.astral.sh/uv/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

> A self-contained Python + SQLite project that models a **Customer → Sale → Item** relational schema and walks through **10 progressive SQL tasks** — from DDL design and data seeding through multi-table joins, aggregations, and reusable SQL views.

---

## Table of Contents

- [Overview](#overview)
- [Schema](#schema)
- [Tasks Covered](#tasks-covered)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
- [Sample Output](#sample-output)
- [Design Decisions](#design-decisions)
- [License](#license)

---

## Overview

This project demonstrates practical SQLite skills in a realistic retail scenario. Each task builds on the previous one, progressing from basic table creation to advanced SQL views that aggregate weekly sales data. The entire pipeline runs from a single command and recreates the database fresh on every execution.

---

## Schema

```
┌──────────────────────┐         ┌──────────────────────────────────────────┐
│      Customer        │         │                  Sale                    │
├──────────────────────┤         ├──────────────────────────────────────────┤
│ cust_id  INTEGER  PK │◄────────│ cust_id  INTEGER  NOT NULL  FK           │
│ cust_name TEXT NOT NULL│       │ bill_no  INTEGER  PRIMARY KEY            │
└──────────────────────┘         │ bill_date DATE    NOT NULL               │
                                 │ item_id  INTEGER  NOT NULL  FK           │
┌──────────────────────┐         │ qty_sold INTEGER  CHECK(qty_sold > 0)    │
│        Item          │         └──────────────────────────────────────────┘
├──────────────────────┤                          │
│ item_id  INTEGER  PK │◄────────────────────────┘
│ item_name TEXT NOT NULL│
│ price    INTEGER NOT NULL CHECK(price > 0)      │
└──────────────────────┘
```

**Integrity constraints enforced:**
- Primary keys on all three tables
- Foreign keys: `Sale.cust_id → Customer`, `Sale.item_id → Item`
- `CHECK` constraints: `price > 0`, `qty_sold > 0`
- `PRAGMA foreign_keys = ON` enabled at connection time

---

## Tasks Covered

| # | Task | SQL Feature |
|---|------|-------------|
| 1 | Create tables with integrity constraints | `DDL`, `PK`, `FK`, `CHECK` |
| 2 | Insert ~10 records into each table | `INSERT`, `executemany` |
| 3 | List all bills for today with customer name & item number | `JOIN`, `WHERE DATE` |
| 4 | Full bill breakdown — qty, unit price, computed amount | `Multi-JOIN`, computed column |
| 5 | Customers who purchased any item priced > ₹200 | `DISTINCT`, `JOIN`, `WHERE` |
| 6 | Purchase count per customer (descending) | `GROUP BY`, `COUNT`, `ORDER BY` |
| 7 | All products purchased by a specific customer | `JOIN`, parameterised filter |
| 8 | Distinct items sold today | `DISTINCT`, `WHERE DATE` |
| 9 | Create `BillView` — denormalised sale line view | `CREATE VIEW` |
| 10 | Create `WeeklySalesView` — daily aggregated sales (last 7 days) | `CREATE VIEW`, `SUM`, `GROUP BY`, date arithmetic |

---

## Tech Stack

| Tool | Purpose |
|------|---------|
| **Python 3.13** | Runtime |
| **SQLite 3** | Embedded relational database (zero-config) |
| **`sqlite3`** (stdlib) | Database driver |
| **`uv`** | Fast Python package & project manager |

No third-party runtime dependencies — the entire project uses the Python standard library.

---

## Project Structure

```
demo1/
├── main.py                       # Entry point — imports and calls main()
├── customer_sale_experiment.py   # All 10 task implementations
├── pyproject.toml                # Project metadata, scripts, and tool config
├── uv.lock                       # Reproducible dependency lock file
├── .python-version               # Pins Python 3.13 for uv
├── .gitignore                    # Excludes .db files, .venv, IDE artefacts
└── README.md                     # This file
```

> **Note:** `customer_sale.db` is intentionally excluded from version control. It is a runtime artefact re-created on every run.

---

## Getting Started

### Prerequisites

- Python 3.13 or later
- [`uv`](https://docs.astral.sh/uv/getting-started/installation/) *(recommended)* **or** plain Python

### Run with `uv` (recommended)

```bash
# Clone the repository
git clone https://github.com/Vishalkumarjaiswal16/demo.git
cd demo/demo1

# Run directly — uv manages the environment automatically
uv run main.py
```

### Run with plain Python

```bash
# Clone the repository
git clone https://github.com/Vishalkumarjaiswal16/demo.git
cd demo/demo1

# Create and activate a virtual environment
python -m venv .venv
.venv\Scripts\activate      # Windows
# source .venv/bin/activate  # macOS / Linux

# Run
python main.py
```

---

## Sample Output

```
================================================================================
  Task 4: Total bill details — qty_sold, price, amount
================================================================================

  bill_no | bill_date  | cust_name    | item_name  | qty_sold | price | amount
  --------+------------+--------------+------------+----------+-------+-------
  101     | 2026-04-22 | Arun Kumar   | Laptop     | 1        | 55000 | 55000
  102     | 2026-04-22 | Priya Sharma | Keyboard   | 2        | 300   | 600
  103     | 2026-04-22 | Vikram Singh | Headphones | 3        | 250   | 750
  ...

================================================================================
  [OK] All 10 tasks completed successfully!
================================================================================
```

---

## Design Decisions

- **Context manager for DB connection** — `get_connection()` is a `@contextmanager` that auto-commits on success and rolls back on any exception, guaranteeing no partial writes are left in the database.
- **Structured logging via `logging`** — DDL operations emit `INFO`-level log lines (timestamped) so execution is auditable without polluting the SQL output.
- **Type hints throughout** — every public function is fully annotated (`sqlite3.Connection`, `list[tuple]`, `Generator`) for IDE support and static analysis.
- **`__all__` export list** — the module explicitly exports only `main`, keeping the public API surface minimal and intentional.
- **Idempotent execution** — all `CREATE TABLE` and `CREATE VIEW` statements are preceded by `DROP … IF EXISTS`, so the script can be re-run safely at any time.
- **No external dependencies** — the project deliberately uses only the Python standard library, keeping the setup as simple as possible.

---

## License

This project is licensed under the [MIT License](LICENSE).
