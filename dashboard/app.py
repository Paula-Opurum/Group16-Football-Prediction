
import os
import pandas as pd
import plotly.express as px
from dash import Dash, html, dcc, Input, Output

# =====================================================
# 1. LOAD CLEANED DATA
# =====================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(
    BASE_DIR, "..", "data", "cleaned_epl_matches.csv"
)

df = pd.read_csv(DATA_PATH)

df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
df = df.dropna(subset=["Date", "HomeTeam", "AwayTeam", "FTR"])
df = df.sort_values("Date").reset_index(drop=True)

seasons = [
    "2021/2022",
    "2022/2023",
    "2023/2024",
    "2024/2025",
    "2025/2026"
]

# Assign seasons using the notebook's 380-match grouping
df["Season"] = [
    seasons[min(i // 380, len(seasons) - 1)]
    for i in range(len(df))
]

numeric_columns = [
    "FTHG", "FTAG", "B365H", "B365D", "B365A",
    "HST", "AST", "HC", "AC", "HY", "AY", "HR", "AR"
]

for column in numeric_columns:
    if column in df.columns:
        df[column] = pd.to_numeric(df[column], errors="coerce")

df["TotalGoals"] = df["FTHG"] + df["FTAG"]

teams = sorted(
    set(df["HomeTeam"].dropna()) |
    set(df["AwayTeam"].dropna())
)

# =====================================================
# 2. RECENT FORM - NOTEBOOK METHOD
# =====================================================

records = []

for idx, row in df.iterrows():

    home_points = (
        3 if row["FTR"] == "H"
        else 1 if row["FTR"] == "D"
        else 0
    )

    away_points = (
        3 if row["FTR"] == "A"
        else 1 if row["FTR"] == "D"
        else 0
    )

    records.append({
        "MatchID": idx,
        "Date": row["Date"],
        "Team": row["HomeTeam"],
        "Venue": "H",
        "Pts": home_points
    })

    records.append({
        "MatchID": idx,
        "Date": row["Date"],
        "Team": row["AwayTeam"],
        "Venue": "A",
        "Pts": away_points
    })

team_log = pd.DataFrame(records)

team_log = team_log.sort_values(
    ["Team", "Date", "MatchID"]
)

team_log["Prev5_Pts"] = (
    team_log.groupby("Team")["Pts"]
    .transform(
        lambda s: s.shift(1).rolling(5, min_periods=5).sum()
    )
)

h_form = (
    team_log[team_log["Venue"] == "H"]
    [["MatchID", "Prev5_Pts"]]
    .rename(columns={"Prev5_Pts": "Home_Prev5_Pts"})
)

a_form = (
    team_log[team_log["Venue"] == "A"]
    [["MatchID", "Prev5_Pts"]]
    .rename(columns={"Prev5_Pts": "Away_Prev5_Pts"})
)

form_df = (
    df.reset_index()
    .rename(columns={"index": "MatchID"})
    .merge(h_form, on="MatchID")
    .merge(a_form, on="MatchID")
)

form_df = form_df.dropna(
    subset=["Home_Prev5_Pts", "Away_Prev5_Pts"]
).copy()

form_df["Form_Diff"] = (
    form_df["Home_Prev5_Pts"] -
    form_df["Away_Prev5_Pts"]
)

form_categories = [
    "Away Better Form (≤ -4 pts)",
    "Similar Form (-3 to +3 pts)",
    "Home Better Form (≥ +4 pts)"
]

form_df["Form_Advantage"] = pd.cut(
    form_df["Form_Diff"],
    bins=[-16, -4, 3, 16],
    labels=form_categories
)

# =====================================================
# 3. DASHBOARD DESIGN
# =====================================================

app = Dash(__name__, title="Group 16 EPL Football Dashboard")
server = app.server

COLORS = {
    "background": "#F5F7FB",
    "card": "#FFFFFF",
    "primary": "#142D4E",
    "accent": "#2878B5",
    "text": "#263445"
}


def finding_card(question, finding, graph_id):
    return html.Div(
        [
            html.H3(
                question,
                style={"color": COLORS["primary"]}
            ),
            html.Div(
                finding,
                id=f"{graph_id}-finding",
                style={
                    "backgroundColor": "#EAF2FA",
                    "padding": "14px",
                    "borderRadius": "8px",
                    "marginBottom": "15px",
                    "color": COLORS["text"]
                }
            ),
            dcc.Graph(id=graph_id)
        ],
        style={
            "backgroundColor": COLORS["card"],
            "padding": "22px",
            "borderRadius": "12px",
            "marginBottom": "22px",
            "boxShadow": "0 2px 8px rgba(0,0,0,0.06)"
        }
    )


def kpi_card(title, component_id):
    return html.Div(
        [
            html.P(
                title,
                style={"color": "#64748B"}
            ),
            html.H2(
                "0",
                id=component_id,
                style={"color": COLORS["primary"]}
            )
        ],
        style={
            "backgroundColor": "white",
            "padding": "18px",
            "borderRadius": "10px",
            "flex": "1",
            "minWidth": "160px",
            "textAlign": "center"
        }
    )


# =====================================================
# 4. DASHBOARD LAYOUT
# =====================================================

app.layout = html.Div(
    [
        html.Div(
            [
                html.H1("Predicting Football Match Results"),
                html.P(
                    "Group 16 | SEN 381 | English Premier League "
                    "Analysis (2021/2022 – 2025/2026)"
                )
            ],
            style={
                "backgroundColor": COLORS["primary"],
                "color": "white",
                "padding": "28px 35px"
            }
        ),

        html.Div(
            [
                html.H3("Dashboard Overview"),

                html.Div(
                    [
                        kpi_card("Matches Analysed", "kpi-matches"),
                        kpi_card("Home Win Rate", "kpi-home"),
                        kpi_card("Average Goals", "kpi-goals"),
                        kpi_card("Bet365 Accuracy", "kpi-odds")
                    ],
                    style={
                        "display": "flex",
                        "gap": "15px",
                        "flexWrap": "wrap",
                        "marginBottom": "25px"
                    }
                ),

                html.Div(
                    [
                        html.Div(
                            [
                                html.Label("Select Season"),
                                dcc.Dropdown(
                                    id="season-filter",
                                    options=[
                                        {"label": s, "value": s}
                                        for s in seasons
                                    ],
                                    value=seasons,
                                    multi=True,
                                    placeholder="Select seasons"
                                )
                            ],
                            style={"flex": "1", "minWidth": "220px"}
                        ),

                        html.Div(
                            [
                                html.Label("Select Team"),
                                dcc.Dropdown(
                                    id="team-filter",
                                    options=[
                                        {"label": "All Teams", "value": "All"}
                                    ] + [
                                        {"label": t, "value": t}
                                        for t in teams
                                    ],
                                    value="All",
                                    clearable=False
                                )
                            ],
                            style={"flex": "1", "minWidth": "220px"}
                        )
                    ],
                    style={
                        "display": "flex",
                        "gap": "20px",
                        "flexWrap": "wrap",
                        "marginBottom": "30px"
                    }
                ),

                finding_card(
                    "RQ1: How often do home teams win, draw or lose?",
                    "Match outcome distribution across the selected matches.",
                    "chart-q1"
                ),

                finding_card(
                    "RQ2: How do goals differ across seasons?",
                    "Average goals scored per match in each season.",
                    "chart-q2"
                ),

                finding_card(
                    "RQ2: Which teams have the highest goal differences?",
                    "Combined goal difference for the selected matches.",
                    "chart-gd"
                ),

                finding_card(
                    "RQ3: How accurately do Bet365 favourites predict outcomes?",
                    "Comparison of home, away and overall favourite accuracy.",
                    "chart-q3"
                ),

                finding_card(
                    "RQ4: How is recent form related to the next match result?",
                    "Match outcome shares grouped by previous five-match form.",
                    "chart-q4"
                ),

                finding_card(
                    "RQ5: How do in-game statistics differ by match outcome?",
                    "Average shots, corners and cards for home and away teams.",
                    "chart-q5"
                )
            ],
            style={
                "padding": "28px 4%",
                "maxWidth": "1450px",
                "margin": "auto"
            }
        )
    ],
    style={
        "backgroundColor": COLORS["background"],
        "minHeight": "100vh",
        "fontFamily": "Arial, sans-serif"
    }
)


# =====================================================
# 5. DASHBOARD CALLBACK
# =====================================================

@app.callback(
    [
        Output("kpi-matches", "children"),
        Output("kpi-home", "children"),
        Output("kpi-goals", "children"),
        Output("kpi-odds", "children"),

        Output("chart-q1", "figure"),
        Output("chart-q2", "figure"),
        Output("chart-gd", "figure"),
        Output("chart-q3", "figure"),
        Output("chart-q4", "figure"),
        Output("chart-q5", "figure"),

        Output("chart-q1-finding", "children"),
        Output("chart-q2-finding", "children"),
        Output("chart-gd-finding", "children"),
        Output("chart-q3-finding", "children"),
        Output("chart-q4-finding", "children"),
        Output("chart-q5-finding", "children")
    ],
    [
        Input("season-filter", "value"),
        Input("team-filter", "value")
    ]
)
def update_dashboard(selected_seasons, selected_team):

    if not selected_seasons:
        selected_seasons = []

    selected = df[
        df["Season"].isin(selected_seasons)
    ].copy()

    if selected_team != "All":
        selected = selected[
            (selected["HomeTeam"] == selected_team) |
            (selected["AwayTeam"] == selected_team)
        ].copy()

    if selected.empty:
        empty_fig = px.bar(title="No data available for this selection")

        return (
            "0", "0%", "0", "N/A",
            empty_fig, empty_fig, empty_fig,
            empty_fig, empty_fig, empty_fig,
            "No matches available.",
            "No matches available.",
            "No matches available.",
            "No matches available.",
            "No matches available.",
            "No matches available."
        )

    # =================================================
    # KPI CALCULATIONS
    # =================================================

    total_matches = len(selected)

    home_win_rate = (
        (selected["FTR"] == "H").mean() * 100
    )

    average_goals = selected["TotalGoals"].mean()

    # =================================================
    # RQ1: MATCH OUTCOME DISTRIBUTION
    # =================================================

    outcome_counts = (
        selected["FTR"]
        .value_counts()
        .reindex(["H", "D", "A"], fill_value=0)
        .rename_axis("Result")
        .reset_index(name="Matches")
    )

    outcome_counts["Result"] = outcome_counts["Result"].map({
        "H": "Home Win",
        "D": "Draw",
        "A": "Away Win"
    })

    outcome_counts["Percentage"] = (
        outcome_counts["Matches"] / total_matches * 100
    )

    q1_fig = px.pie(
        outcome_counts,
        names="Result",
        values="Matches",
        title="Distribution of Match Outcomes",
        hole=0.35
    )

    q1_finding = (
        f"Home wins: {outcome_counts.loc[0, 'Percentage']:.2f}%; "
        f"draws: {outcome_counts.loc[1, 'Percentage']:.2f}%; "
        f"away wins: {outcome_counts.loc[2, 'Percentage']:.2f}%."
    )

    # =================================================
    # RQ2: AVERAGE GOALS BY SEASON
    # =================================================

    goals_by_season = (
        selected.groupby("Season", as_index=False)
        .agg(
            AverageGoals=("TotalGoals", "mean"),
            TotalGoals=("TotalGoals", "sum")
        )
    )

    q2_fig = px.bar(
        goals_by_season,
        x="Season",
        y="AverageGoals",
        text_auto=".2f",
        title="Average Goals per Match by Season",
        labels={
            "AverageGoals": "Average Goals per Match",
            "Season": "Season"
        }
    )

    highest_scoring = goals_by_season.loc[
        goals_by_season["AverageGoals"].idxmax()
    ]

    q2_finding = (
        f"{highest_scoring['Season']} had the highest scoring "
        f"average in this selection: "
        f"{highest_scoring['AverageGoals']:.2f} goals per match."
    )

    # =================================================
    # RQ2: TEAM GOAL DIFFERENCE
    # =================================================

    home_stats = selected.groupby("HomeTeam").agg(
        GoalsScored=("FTHG", "sum"),
        GoalsConceded=("FTAG", "sum")
    )

    away_stats = selected.groupby("AwayTeam").agg(
        GoalsScored=("FTAG", "sum"),
        GoalsConceded=("FTHG", "sum")
    )

    team_stats = home_stats.add(away_stats, fill_value=0)
    team_stats.index.name = "Team"
    team_stats = team_stats.reset_index()

    team_stats["GoalDifference"] = (
        team_stats["GoalsScored"] -
        team_stats["GoalsConceded"]
    )

    if selected_team != "All":
        team_stats = team_stats[
            team_stats["Team"] == selected_team
        ]

    team_stats = team_stats.sort_values(
        "GoalDifference", ascending=False
    ).head(10)

    qgd_fig = px.bar(
        team_stats,
        x="Team",
        y="GoalDifference",
        title="Top Teams by Goal Difference",
        labels={"GoalDifference": "Goal Difference"},
        text_auto=True
    )

    if not team_stats.empty:
        top_team = team_stats.iloc[0]

        gd_finding = (
            f"{top_team['Team']} has the highest goal difference "
            f"in this selection: "
            f"{top_team['GoalDifference']:.0f}."
        )
    else:
        gd_finding = "No team goal-difference data available."

    # =================================================
    # RQ3: BET365 FAVOURITE ACCURACY
    # =================================================

    odds_data = selected.dropna(
        subset=["B365H", "B365D", "B365A"]
    ).copy()

    if not odds_data.empty:

        odds_data["Favourite"] = odds_data[
            ["B365H", "B365D", "B365A"]
        ].idxmin(axis=1)

        odds_data["Favourite"] = odds_data["Favourite"].map({
            "B365H": "Home Favourite",
            "B365D": "Draw Favourite",
            "B365A": "Away Favourite"
        })

        odds_data["Correct"] = (
            (
                (odds_data["Favourite"] == "Home Favourite") &
                (odds_data["FTR"] == "H")
            ) |
            (
                (odds_data["Favourite"] == "Draw Favourite") &
                (odds_data["FTR"] == "D")
            ) |
            (
                (odds_data["Favourite"] == "Away Favourite") &
                (odds_data["FTR"] == "A")
            )
        )

        accuracy = (
            odds_data.groupby("Favourite", as_index=False)
            .agg(Accuracy=("Correct", "mean"))
        )

        accuracy["Accuracy"] *= 100

        overall_accuracy = (
            odds_data["Correct"].mean() * 100
        )

        home_accuracy = odds_data.loc[
            odds_data["Favourite"] == "Home Favourite",
            "Correct"
        ].mean() * 100

        away_accuracy = odds_data.loc[
            odds_data["Favourite"] == "Away Favourite",
            "Correct"
        ].mean() * 100

        q3_fig = px.bar(
            accuracy,
            x="Favourite",
            y="Accuracy",
            text_auto=".2f",
            title="Bet365 Favourite Accuracy",
            labels={"Accuracy": "Correct Outcomes (%)"}
        )

        odds_kpi = f"{overall_accuracy:.2f}%"

        q3_finding = (
            f"Overall Bet365 favourite accuracy was "
            f"{overall_accuracy:.2f}%. "
            f"Home favourites: {home_accuracy:.2f}%; "
            f"away favourites: {away_accuracy:.2f}%."
        )

    else:
        q3_fig = px.bar(title="No Bet365 odds available")
        odds_kpi = "N/A"
        q3_finding = "No complete Bet365 odds available."

    # =================================================
    # RQ4: RECENT FIVE-MATCH FORM
    # =================================================

    selected_form = form_df[
        form_df["Season"].isin(selected_seasons)
    ].copy()

    if selected_team != "All":
        selected_form = selected_form[
            (selected_form["HomeTeam"] == selected_team) |
            (selected_form["AwayTeam"] == selected_team)
        ]

    if not selected_form.empty:

        # Notebook's original crosstab calculation
        form_summary = pd.crosstab(
            selected_form["Form_Advantage"],
            selected_form["FTR"],
            normalize="index"
        )[["H", "D", "A"]] * 100

        form_summary = form_summary.rename(
            columns={
                "H": "Home Win",
                "D": "Draw",
                "A": "Away Win"
            }
        )

        form_chart_data = (
            form_summary.reset_index()
            .melt(
                id_vars="Form_Advantage",
                var_name="Result",
                value_name="Percentage"
            )
        )

        q4_fig = px.bar(
            form_chart_data,
            x="Form_Advantage",
            y="Percentage",
            color="Result",
            barmode="stack",
            title="Match Outcomes by Previous Five-Match Form",
            labels={
                "Form_Advantage": "Pre-Match Form Comparison",
                "Percentage": "Share of Matches (%)"
            },
            category_orders={
                "Form_Advantage": form_categories,
                "Result": ["Home Win", "Draw", "Away Win"]
            }
        )

        q4_fig.update_layout(
            xaxis_tickangle=0,
            yaxis_range=[0, 100]
        )

        form_finding = (
            "The chart compares home wins, draws and away wins "
            "across the recent-form groups represented in the data."
        )

    else:
        q4_fig = px.bar(title="No recent-form data available")
        form_finding = (
            "There are not enough previous matches to calculate "
            "recent form for this selection."
        )

    # =================================================
    # RQ5: IN-GAME STATISTICS
    # =================================================

    stat_columns = [
        "HST", "AST", "HC", "AC",
        "HY", "AY", "HR", "AR"
    ]

    stats_data = selected.dropna(
        subset=stat_columns
    ).copy()

    if not stats_data.empty:

        stats = (
            stats_data.groupby("FTR")[stat_columns]
            .mean()
            .reindex(["A", "D", "H"])
            .reset_index()
        )

        stats["FTR"] = stats["FTR"].map({
            "A": "Away Win",
            "D": "Draw",
            "H": "Home Win"
        })

        q5_fig = px.bar(
            stats,
            x="FTR",
            y=stat_columns,
            barmode="group",
            title="Average In-Game Statistics by Match Result",
            labels={
                "FTR": "Full-Time Result",
                "value": "Average per Match",
                "variable": "Statistic"
            }
        )

        home_shots = stats.loc[
            stats["FTR"] == "Home Win", "HST"
        ].iloc[0]

        away_shots = stats.loc[
            stats["FTR"] == "Away Win", "AST"
        ].iloc[0]

        q5_finding = (
            f"Home-win matches averaged {home_shots:.2f} "
            f"home shots on target, while away-win matches "
            f"averaged {away_shots:.2f} away shots on target."
        )

    else:
        q5_fig = px.bar(title="No in-game statistics available")
        q5_finding = "No complete in-game statistics available."

    # =================================================
    # RETURN DASHBOARD OUTPUTS
    # =================================================

    return (
        f"{total_matches:,}",
        f"{home_win_rate:.2f}%",
        f"{average_goals:.2f}",
        odds_kpi,

        q1_fig,
        q2_fig,
        qgd_fig,
        q3_fig,
        q4_fig,
        q5_fig,

        q1_finding,
        q2_finding,
        gd_finding,
        q3_finding,
        form_finding,
        q5_finding
    )


# =====================================================
# 6. RUN DASHBOARD
# =====================================================

if __name__ == "__main__":
    app.run(debug=True)
