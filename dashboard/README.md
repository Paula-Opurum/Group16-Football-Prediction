
# Group 16 – EPL Football Match Analysis Dashboard

## Project Overview
This project analyses English Premier League (EPL) match data across five seasons, from 2021/2022 to 2025/2026.

The dashboard presents interactive visualisations that explore match outcomes, goal-scoring patterns, team performance, bookmaker prediction accuracy, recent team form, and in-game statistics.

## Research Questions
1. How does home advantage change across EPL seasons?
2. What are the goal-scoring patterns and goal differences among teams?
3. How accurate are Bet365's match-result favourites?
4. How is recent five-match team form associated with match outcomes?
5. How do shots, corners and cards relate to match results?

## Technologies Used
- Python
- Pandas
- Plotly
- Dash
- Gunicorn

## Project Structure
- `app.py` – Dashboard application.
- `requirements.txt` – Python dependencies.
- `render.yaml` – Render deployment configuration.
- `../data/cleaned_epl_matches.csv` – Cleaned EPL dataset.

## How to Run Locally
1. Install Python.
2. Install dependencies:

   `pip install -r requirements.txt`

3. Run the dashboard:

   `python app.py`

4. Open `http://127.0.0.1:8050/` in your browser.

## Group
Group 16 – SEN 381
