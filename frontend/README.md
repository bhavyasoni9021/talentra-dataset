# Talentra browser workspace

Open **Start Talentra.command** on macOS, or run the commands below from this folder. Use Node.js 22.13+ and a current desktop browser. Installation and the first build need internet access. The build caches Parquet and ICU support locally. Further runs use the installed files.

```sh
npm ci
npm run build
npm start
```

Open [the local workspace](http://127.0.0.1:4173). Stop the static preview with Ctrl+C. Rebuild and restart after changing the source or regenerating the KPI pack.

## Where the data comes from

- Extract each [release](https://github.com/bhavyasoni9021/talentra-dataset/releases) into its matching folder. The first full v2 table should be at `../dataset-v2/data/country.parquet`. Keep the v1 tables in `../dataset-v1/data/`.
- The local preview links the available full tables by name. It binds to loopback and serves the app and static files. SQL runs inside a DuckDB-Wasm worker. Full tables stay outside the compiled app and Git.
- If a table is missing, choose **Connect files** and select the matching data directory. The picker checks names and sizes against the release manifest. To verify content hashes, run the release's `use.py verify`. Choose a new folder after switching releases.
- Overview numbers and stakeholder results use saved release reports. **Inspect SQL**, the hiring simulator and table previews run fresh queries against the selected files. The reporting date is 18 December 2026 UTC. Neither the reports nor the synthetic records are live production feeds.
- The workspace accepts a single read-only SELECT or WITH query using table names. Results and CSV exports are capped at 500 rows. Summaries still read the full selected population. Browser memory limits can affect large joins. Cancel a slow query to reset its worker. Use trusted queries on this local demo.
- The history panel records the last 20 successful queries in the current tab. It separately shows query execution time and total client time including setup. The release benchmarks measure native DuckDB.

## Three-minute walkthrough

1. Open **Overview**. Switch between reached and current stages. Of 350,000 historical offers, 250,000 remain at the offered stage.
2. Open **Stakeholder KPIs**. Select **Hiring managers** and inspect the calculation for acceptance to joining. Open **Withdrawals by role** and run the SQL.
3. Select **Hiring simulator** in v2. Count positions over 1, 3 and 7 days. Expect 30, 194 and 977 respectively. Show the queue and trace position 68. The previous withdrawal belongs to a different applicant.
4. Select **Customer support**. Show why 1,250 of 6,250 sufficiently old urgent tickets remain unresolved. Open the urgent ticket queue.
5. Open **3D schema**. Rotate the model and select a table. Preview records or follow a foreign key. Finish with **Performance** and distinguish local query time from the saved benchmark.

## Verification

Run `npm test` after building with both releases available. It executes all KPIs and drill-downs using the local Wasm engine. With the app running, `npm run test:interface` exercises the compiled UI and worker in a simulated browser using Node and curl. For a real Chromium test set the BROWSER environment variable to its executable and run `npm run test:browser`. The static launch workflow uses file symlinks and targets macOS and Linux.
