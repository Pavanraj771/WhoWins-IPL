import pandas as pd
import numpy as np
import pickle
import os
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder
from sklearn.pipeline import Pipeline
import warnings
warnings.filterwarnings('ignore')

# Paths
base_dir = r"c:\Users\PAVAN RAJ\Desktop\WhoWins IPL\backend"
data_dir = os.path.join(base_dir, "venv", "data")
matches_path = os.path.join(data_dir, "matches.csv")
deliveries_path = os.path.join(data_dir, "deliveries.csv")

print("Loading data...")
matches = pd.read_csv(matches_path)
deliveries = pd.read_csv(deliveries_path)

# Dictionary for renaming older teams to current equivalents
team_mapping = {
    'Delhi Daredevils': 'Delhi Capitals',
    'Kings XI Punjab': 'Punjab Kings',
    'Deccan Chargers': 'Sunrisers Hyderabad',
    'Royal Challengers Bangalore': 'Royal Challengers Bengaluru'
}

# Apply mappings
for df in [matches, deliveries]:
    if 'team1' in df.columns:
        df['team1'] = df['team1'].replace(team_mapping)
        df['team2'] = df['team2'].replace(team_mapping)
        df['winner'] = df['winner'].replace(team_mapping)
        df['toss_winner'] = df['toss_winner'].replace(team_mapping)
    if 'batting_team' in df.columns:
        df['batting_team'] = df['batting_team'].replace(team_mapping)
        df['bowling_team'] = df['bowling_team'].replace(team_mapping)

# Focus only on teams currently playing (or the primary ones)
teams = [
    'Chennai Super Kings',
    'Delhi Capitals',
    'Gujarat Titans',
    'Kolkata Knight Riders',
    'Lucknow Super Giants',
    'Mumbai Indians',
    'Punjab Kings',
    'Rajasthan Royals',
    'Royal Challengers Bengaluru',
    'Sunrisers Hyderabad'
]

print("Cleaning data...")
# Filter matches
matches = matches[matches['team1'].isin(teams)]
matches = matches[matches['team2'].isin(teams)]
matches = matches[matches['method'] != 'D/L'] # Drop D/L affected matches

# Keep relevant columns from matches
match_df = matches[['id', 'city', 'winner', 'target_runs']]

# Filter for 2nd innings and merge
delivery_df = deliveries[deliveries['inning'] == 2]
delivery_df = delivery_df.merge(match_df, left_on='match_id', right_on='id')

# Calculate current score
delivery_df['current_score'] = delivery_df.groupby('match_id')['total_runs'].cumsum()

# Runs left
delivery_df['runs_left'] = delivery_df['target_runs'] - delivery_df['current_score']
delivery_df['runs_left'] = delivery_df['runs_left'].apply(lambda x: 0 if x < 0 else x)

# Balls left
delivery_df['balls_left'] = 120 - (delivery_df['over'] * 6 + delivery_df['ball'])
delivery_df['balls_left'] = delivery_df['balls_left'].apply(lambda x: 0 if x < 0 else x)

# Wickets left
delivery_df['is_wicket'] = delivery_df['is_wicket'].fillna(0).astype(int)
delivery_df['wickets_fallen'] = delivery_df.groupby('match_id')['is_wicket'].cumsum()
delivery_df['wickets_left'] = 10 - delivery_df['wickets_fallen']

# Current Run Rate (CRR)
# Add small epsilon to avoid division by zero
delivery_df['crr'] = (delivery_df['current_score'] * 6) / (120 - delivery_df['balls_left'] + 0.001)

# Required Run Rate (RRR)
delivery_df['rrr'] = (delivery_df['runs_left'] * 6) / (delivery_df['balls_left'] + 0.001)

# Result mapping
def result(row):
    return 1 if row['batting_team'] == row['winner'] else 0

delivery_df['result'] = delivery_df.apply(result, axis=1)

# Select final columns
final_df = delivery_df[['batting_team', 'bowling_team', 'city', 'runs_left', 'balls_left', 'wickets_left', 'target_runs', 'crr', 'rrr', 'result']]
final_df = final_df.dropna()
final_df = final_df[final_df['balls_left'] != 0] # Avoid last ball extremes

print("Preparing for training...")
X = final_df.drop('result', axis=1)
y = final_df['result']

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

# Scikit-Learn Pipeline
# Try sparse_output for newer sklearn versions, fallback to sparse for older
try:
    ohe = OneHotEncoder(sparse_output=False, drop='first')
except TypeError:
    ohe = OneHotEncoder(sparse=False, drop='first')

trf = ColumnTransformer([
    ('trf', ohe, ['batting_team', 'bowling_team', 'city'])
], remainder='passthrough')

pipe = Pipeline(steps=[
    ('step1', trf),
    ('step2', RandomForestClassifier(n_estimators=100, random_state=42))
])

print("Training Random Forest model (this might take a minute)...")
pipe.fit(X_train, y_train)

y_pred = pipe.predict(X_test)
acc = accuracy_score(y_test, y_pred)
print(f"Model Accuracy: {acc * 100:.2f}%")

model_path = os.path.join(base_dir, 'model.pkl')
pickle.dump(pipe, open(model_path, 'wb'))
print(f"Success! Model saved to: {model_path}")

# ==========================================
# PRE-MATCH PREDICTION MODEL TRAINING
# ==========================================
print("\n--- Training Pre-Match Model ---")
pre_matches = pd.read_csv(matches_path)

# Apply mappings
for col in ['team1', 'team2', 'winner', 'toss_winner']:
    if col in pre_matches.columns:
        pre_matches[col] = pre_matches[col].replace(team_mapping)

pre_matches = pre_matches[pre_matches['team1'].isin(teams)]
pre_matches = pre_matches[pre_matches['team2'].isin(teams)]
pre_matches = pre_matches[pre_matches['method'] != 'D/L']

# Clean NA
pre_matches.dropna(subset=['city', 'winner', 'toss_winner', 'toss_decision'], inplace=True)

# Target: 1 if team1 wins, else 0 (team2 wins)
pre_matches['target'] = (pre_matches['winner'] == pre_matches['team1']).astype(int)

final_pre_df = pre_matches[['team1', 'team2', 'city', 'toss_winner', 'toss_decision', 'target']]

print("Preparing pre-match data...")
X_pre = final_pre_df.drop('target', axis=1)
y_pre = final_pre_df['target']

X_train_p, X_test_p, y_train_p, y_test_p = train_test_split(X_pre, y_pre, test_size=0.2, random_state=42)

try:
    ohe_pre = OneHotEncoder(sparse_output=False, drop='first', handle_unknown='ignore')
except TypeError:
    ohe_pre = OneHotEncoder(sparse=False, drop='first', handle_unknown='ignore')

trf_pre = ColumnTransformer([
    ('trf', ohe_pre, ['team1', 'team2', 'city', 'toss_winner', 'toss_decision'])
], remainder='passthrough')

pipe_pre = Pipeline(steps=[
    ('step1', trf_pre),
    ('step2', RandomForestClassifier(n_estimators=100, random_state=42))
])

print("Training Pre-Match Random Forest Model...")
pipe_pre.fit(X_train_p, y_train_p)

acc_pre = accuracy_score(y_test_p, pipe_pre.predict(X_test_p))
print(f"Pre-Match Model Accuracy: {acc_pre * 100:.2f}%")

pre_model_path = os.path.join(base_dir, 'pre_match_model.pkl')
pickle.dump(pipe_pre, open(pre_model_path, 'wb'))
print(f"Success! Pre-match model saved to: {pre_model_path}")
