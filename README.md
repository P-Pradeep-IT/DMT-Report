# Online Food Delivery Peak Time Prediction

A beginner-friendly Python Flask project that analyses historical online food delivery orders.

## Modules
1. Order Data Collection
2. Data Preprocessing
3. Peak Time Analysis
4. Popular Dish Analysis
5. Data Visualisation and Reporting

## Requirements
- Python 3.10 or later
- Internet connection for the first installation of packages

## Run on Windows
1. Extract the ZIP file.
2. Open the extracted folder in VS Code.
3. Open Terminal in VS Code.
4. Create a virtual environment (recommended):

   `python -m venv venv`

5. Activate it:

   `venv\Scripts\activate`

6. Install packages:

   `pip install -r requirements.txt`

7. Run the application:

   `python app.py`

8. Open this address in your browser:

   `http://127.0.0.1:5000`

The application automatically creates an SQLite database named `orders.db` and inserts sample records the first time it runs.

## CSV upload format
Your CSV must contain these column names:

`order_date,order_time,dish_name,quantity`

Example:
`2026-10-01,12:30,Chicken Biryani,2`

## Features
- Dashboard with total order records, total quantity, busiest hour and busiest period
- Add individual order records
- Upload CSV datasets
- Basic preprocessing: invalid rows, missing values and duplicate rows are skipped during CSV import
- Peak ordering hour and time-period analysis
- Popular dishes ranked by total quantity
- Graphs for hourly orders, time periods and popular dishes
- Excel report download

## Important project note
This version analyses historical order records to identify peak periods. It does not train a machine-learning model or claim to predict future orders. If the project requires true future forecasting, a forecasting model and suitable historical dataset should be added as a separate enhancement.

## Database
The SQLite database is created automatically as `orders.db`. To restore the sample dataset, use the "Restore Sample Data" link on the dashboard. This replaces the current records with the built-in sample data.
