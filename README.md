# Blood Donation and Inventory Analytics Dashboard

A beginner-friendly college project that adapts inventory and stock monitoring concepts to blood-bank inventory.

## Features
- Reads separate blood stock, donation, and distribution CSV files.
- Uses Pandas for loading, filtering, cleaning date fields, and aggregation.
- Creates a SQLite database and SQL view for blood-group inventory summaries.
- Calculates stock by blood group.
- Shows low-stock alerts using reorder levels.
- Tracks donations and blood issued to hospitals.
- Monitors approved donation batches approaching expiry.
- Classifies blood groups as fast-moving or slow-moving using issued units.
- Displays Plotly charts and CSV downloads.

## Project structure

```text
Blood_Donation_Inventory_Analytics/
├── app.py
├── requirements.txt
├── README.md
└── data/
    ├── blood_stock.csv
    ├── donations.csv
    └── distribution.csv
```

## Requirements
- Python 3.9 or newer
- Internet connection for installing packages (first time only)

## How to run on Windows

1. Extract the ZIP file.
2. Open the extracted `Blood_Donation_Inventory_Analytics` folder.
3. Click the address bar in File Explorer, type `cmd`, and press Enter.
4. Run:

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

5. Streamlit will show a local URL, usually `http://localhost:8501`. Open it in your browser.

## How to run in VS Code

1. Open the extracted project folder in VS Code.
2. Open Terminal > New Terminal.
3. Run the same commands shown above, one at a time.
4. Open the local URL printed in the terminal.

## How to use
- Use the left sidebar to filter by blood group and date range.
- View available stock, donation, and distribution KPIs.
- Check the low-stock warning and expiry table.
- Download stock and donation reports using the buttons.

## How the stock calculation works

Basic inventory formula:

`Calculated Stock = Opening Stock + Approved Donations - Blood Issued`

The dashboard also subtracts expired approved donation units when displaying `Available Stock`. Pending donations are not counted.

## Editing the sample data
- `blood_stock.csv`: one row per blood group, with opening stock and reorder level.
- `donations.csv`: one row per donation batch. Use `Approved` or `Pending` in `screening_status`.
- `distribution.csv`: one row per issue/distribution record.

Keep blood-group labels consistent across all files: `A+`, `A-`, `B+`, `B-`, `AB+`, `AB-`, `O+`, `O-`.

After editing a CSV, click **Refresh dashboard** in the sidebar.

## Important academic note
This is a simplified analytics prototype using synthetic sample data. It is not a clinical blood-bank management system. Real operations require individual unit/component traceability, compatibility checks, screening/test status, storage monitoring, expiry handling, and authorized release workflows. The sample data and aggregate stock formula must not be used for real medical decisions.
