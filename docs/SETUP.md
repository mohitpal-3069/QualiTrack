# Installation, verification and deployment

Run commands from the repository root. The examples use a POSIX shell. On Windows activate with `.venv\Scripts\Activate.ps1` and set environment variables with PowerShell. A running MySQL 8.0 server and an administrator who can create a database and local accounts are required. The SQL uses enforced CHECK constraints and generated passwords. Use MySQL 8.0.18+ within the requested 8.0 series.

## First installation

1. Create the environment and install the pinned application and test dependencies. Use requirements.txt alone for runtime.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m pip check
cp .env.example .env
chmod 600 .env
```

2. Run the bootstrap once in a trusted terminal. Store both generated passwords in a password manager. This assumes new names on a local server. Do not record the terminal output in version control.

```bash
mysql -u root -p < sql/bootstrap.sql
```

3. Edit .env locally. Set DB_USER to qt_loader and DB_PASSWORD to its generated value. Quote the value according to python-dotenv syntax. For passwords with interpolation characters use an environment secret directly. Set DB_SOCKET for socket-only MySQL. Real environment variables override .env. The application constructs the URL from individual values.

```bash
python -m qt.generate
python -m qt.db
mysql -u root -p < sql/grants.sql
```

Generation rewrites only the ten CSV files in data. The loader regenerates the same rows in memory, creates missing tables, then inserts through SQLAlchemy in foreign-key order. If inspections exist it skips loading. MySQL commits schema changes separately. Never rely on a rerun to repair a partial or incompatible database. Check the audit results, back up user changes and use a fresh schema for a clean reseed.

4. Replace loader credentials in .env with qt_app and its password. The grants script locks the loader. The app can read the schema, insert investigations and manage CAPA. Its account cannot change inspection facts or schema. Confirm access and start the server.

```bash
mysql -h 127.0.0.1 -u qt_app -p qualitrack < sql/audit.sql
python -m streamlit run simulation.py --server.address=127.0.0.1 --server.port=8501
```

Open http://127.0.0.1:8501. Expect 10,000 rows, 480 failures and ₹360,286. For socket connections replace the client host option with the socket path using --socket.

## Verification

With the dev dependencies installed, run `python -m pytest -q`. Sixteen tests run without MySQL. Three more require an isolated database named qualitrack_test. As an administrator create that database and a dedicated test account with CREATE, REFERENCES, SELECT, INSERT, UPDATE and DELETE privileges only on qualitrack_test.*. Use a separate shell with DB_NAME=qualitrack_test, DB_USER and DB_PASSWORD set to that test account. Run the same command again. The suite writes test cases and actions, so use a disposable test schema. Keep the running dashboard on its original database.

With the demo server running at port 8501, run `python tests/screens.py`. Set CHROME_BIN to a Chromium executable if it is outside /usr/bin/chromium. This refreshes docs screenshots and tests both downloads. Use the original demo only since the screenshots include visible register data. Browser tests are separate from Pytest.

## Hosting plan

1. Provision a private, backed-up database. Restrict account host patterns to the application hosts. For remote connections set DB_HOST to the server certificate name and DB_CA to a trusted CA file. Require encrypted transport on MySQL. Rehearse restore and key rotation. Review MySQL support status before production adoption.
2. Build a Python 3.12 environment from requirements.txt on a private host. Load secrets through the platform secret manager. Exclude .env, test data with real identifiers and database binaries from the deployment.
3. Run the Streamlit command above under a service manager. Keep it on loopback behind an authenticated HTTPS reverse proxy supporting WebSocket upgrades. Restrict direct access, keep XSRF protection enabled and monitor /_stcore/health plus a separate read-only database probe.
4. Before broader access, implement user identity, authorisation, change history, backups, rate limits and CAPA retention. All current users share one database identity. Anyone with access can modify the register. The private demonstration is unsuitable for unauthenticated public hosting.
5. Smoke-test navigation, access denial, filtered exports, persistence and restore in staging. Roll back by restoring the previous release and validated database backup if required. No hosted deployment was performed.

## Troubleshooting

- A database error can indicate stale credentials, a missing socket, an untrusted certificate, a closed port or a missing grant. Test the same account in the MySQL client and check SHOW GRANTS. The UI intentionally hides SQL details.
- An empty selection can arise because a supplier serves particular orders. Reset the filters. The SPC page always reads the entire quarter for a selected machine.
- An unexpected row count halts the dashboard. Check the audit SQL and inspect joins for missing keys. Restart after reseeding to clear the five-minute snapshot cache.
- If verification fails, provide evidence, reviewer and a review date no later than today. Only an Effective result closes the item. Ineffective items need follow-up.
