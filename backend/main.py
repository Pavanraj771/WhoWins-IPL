# pyrefly: ignore [missing-import]
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import pickle
import pandas as pd
import os

app = FastAPI()

# Allow the frontend to communicate with this backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

base_dir = os.path.dirname(os.path.abspath(__file__))
model_path = os.path.join(base_dir, 'model.pkl')

# Load the trained models
pipe = None
pipe_pre_match = None
try:
    pipe = pickle.load(open(model_path, 'rb'))
except Exception as e:
    print("Live Match Model not found.")

try:
    pre_match_model_path = os.path.join(base_dir, 'pre_match_model.pkl')
    pipe_pre_match = pickle.load(open(pre_match_model_path, 'rb'))
except Exception as e:
    print("Pre-match model not found.")

class MatchInput(BaseModel):
    batting_team: str
    bowling_team: str
    city: str
    target_runs: int
    current_score: int
    overs_completed: float
    wickets_out: int

@app.post("/predict")
def predict_win(match: MatchInput):
    if pipe is None:
        return {"error": "Model not trained yet."}
    
    # Calculate live stats
    runs_left = match.target_runs - match.current_score
    runs_left = 0 if runs_left < 0 else runs_left
    
    # Overs completed format is usually something like 14.3 (14 overs, 3 balls)
    overs_full = int(match.overs_completed)
    balls_in_current_over = int(round((match.overs_completed - overs_full) * 10))
    balls_bowled = (overs_full * 6) + balls_in_current_over
    balls_left = 120 - balls_bowled
    balls_left = 0 if balls_left < 0 else balls_left
    
    wickets_left = 10 - match.wickets_out
    
    crr = (match.current_score * 6) / (balls_bowled if balls_bowled > 0 else 1)
    rrr = (runs_left * 6) / (balls_left if balls_left > 0 else 1)
    
    # Prepare input for the model
    input_df = pd.DataFrame([{
        'batting_team': match.batting_team,
        'bowling_team': match.bowling_team,
        'city': match.city,
        'runs_left': runs_left,
        'balls_left': balls_left,
        'wickets_left': wickets_left,
        'target_runs': match.target_runs,
        'crr': crr,
        'rrr': rrr
    }])
    
    # Predict probabilities
    result = pipe.predict_proba(input_df)
    loss_prob = result[0][0]
    win_prob = result[0][1]
    
    # AI Explainability features
    explanation = []
    if rrr > 10:
        explanation.append("Required Run Rate is very high, putting immense pressure on the batsmen.")
    elif rrr < 6 and runs_left > 0:
        explanation.append("Required Run Rate is well under control, favoring the chasing team.")
        
    if wickets_left <= 3:
        explanation.append("Critical wicket shortage heavily reduces winning chances.")
    elif wickets_left >= 7 and balls_left < 30:
        explanation.append("Plenty of wickets in hand allows for aggressive hitting in the death overs.")
        
    if crr > rrr:
        explanation.append("Current Run Rate is better than Required Run Rate. They are cruising!")
        
    return {
        "batting_team": match.batting_team,
        "bowling_team": match.bowling_team,
        "win_probability": round(win_prob * 100, 1),
        "loss_probability": round(loss_prob * 100, 1),
        "stats": {
            "runs_left": runs_left,
            "balls_left": balls_left,
            "wickets_left": wickets_left,
            "crr": round(crr, 2),
            "rrr": round(rrr, 2)
        },
        "explanations": explanation
    }

class PreMatchInput(BaseModel):
    team1: str
    team2: str
    city: str
    toss_winner: str
    toss_decision: str

@app.post("/predict_pre_match")
def predict_pre_match(match: PreMatchInput):
    if pipe_pre_match is None:
        return {"error": "Pre-match model not trained yet."}
        
    input_df = pd.DataFrame([{
        'team1': match.team1,
        'team2': match.team2,
        'city': match.city,
        'toss_winner': match.toss_winner,
        'toss_decision': match.toss_decision
    }])
    
    result = pipe_pre_match.predict_proba(input_df)
    team2_prob = result[0][0] # 0 = team2 wins
    team1_prob = result[0][1] # 1 = team1 wins
    
    explanation = []
    if match.toss_decision == 'field':
        explanation.append(f"{match.toss_winner} chose to bowl first. Chasing teams historically have a slight advantage in T20s.")
    else:
        explanation.append(f"{match.toss_winner} chose to bat first. Scoreboard pressure will be crucial.")
        
    if team1_prob > 0.6:
        explanation.append(f"Historical stats heavily favor {match.team1} in these conditions.")
    elif team2_prob > 0.6:
        explanation.append(f"Historical stats heavily favor {match.team2} in these conditions.")
    else:
        explanation.append("This is projected to be a highly competitive, evenly matched game!")

    return {
        "team1": match.team1,
        "team2": match.team2,
        "team1_probability": round(team1_prob * 100, 1),
        "team2_probability": round(team2_prob * 100, 1),
        "explanations": explanation
    }
