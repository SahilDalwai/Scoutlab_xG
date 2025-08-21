# streamlit_xg_app.py
# --------------------------------------------------------------
import streamlit as st
from dataclasses import dataclass

# ------------------ Data Structures ------------------
@dataclass
class XGInput:
    name: str
    position: str
    dominant_foot: str
    distance_m: float
    angle_deg: float
    body_part: str
    foot_used: str
    shot_type: str
    assist_type: str
    gk_in_line: str
    technique: str
    game_context: str

@dataclass
class XGBreakdown:
    base_xg: float
    distance_bucket: str
    angle_bucket: str
    body_part: float
    foot_dominance: float
    shot_type: float
    assist_type: float
    gk_positioning: float
    player_position: float
    technique: float
    game_context: float
    conditional_overrides_note: str
    raw_product: float
    final_xg: float

# ------------------ Baselines & Multipliers ------------------
BASE_BY_DISTANCE = [
    (6, 0.70), (12, 0.40), (18, 0.25), (25, 0.10), (999, 0.05)
]
ANGLE_BUCKETS = {"Tight": (0, 30), "Wide": (30, 60), "Central": (60, 90)}
ANGLE_MUL = {"Tight": 0.50, "Wide": 0.70, "Central": 1.00}
BODYPART_MUL = {"Foot": 1.00, "Head": 0.70, "Other": 0.60}
FOOT_DOMINANCE_MUL = {"Dominant": 1.00, "Non-Dominant": 0.75, "N/A": 1.00}
SHOTTYPE_MUL = {"Ground": 1.20, "Volley": 0.50, "Header": 0.85}
ASSIST_MUL = {"Through": 1.10, "Cross": 0.90, "Pass": 1.00, "Dribble": 1.05}
GK_MUL = {"In Line": 0.85, "Not In Line": 1.10}
POSITION_MUL = {"Forward": 1.10, "Midfielder": 1.00, "Defender": 0.85}
TECHNIQUE_MUL = {"Placement": 1.05, "Power": 1.05}
GAME_CONTEXT_MUL = {"Open Play": 1.00, "Set Piece": 0.90}
MIN_XG, MAX_XG = 0.01, 0.99

# ------------------ Helper Functions ------------------
def angle_to_bucket(angle_deg):
    for name, (lo, hi) in ANGLE_BUCKETS.items():
        if lo <= angle_deg <= hi:
            return name
    return "Wide"

def base_xg_from_distance(distance_m):
    for upper, base in BASE_BY_DISTANCE:
        if distance_m <= upper:
            return base
    return BASE_BY_DISTANCE[-1][1]

def apply_explicit_overrides(distance_m, angle_deg, shot_type):
    note = []
    base = base_xg_from_distance(distance_m)
    if distance_m > 18 and angle_deg < 30:
        base = 0.10
        note.append("Override: distance>18m & angle<30° → base=0.10")
    if distance_m < 6 and angle_deg > 60:
        base = 0.80
        note.append("Override: distance<6m & angle>60° → base=0.80")
    if shot_type == "Header" and distance_m >= 20:
        note.append("Header far from goal (≥20m): extra penalty applied")
    return base, "; ".join(note) if note else "None"

def calculate_xg(inp: XGInput):
    angle_bucket = angle_to_bucket(inp.angle_deg)
    angle_mul = ANGLE_MUL[angle_bucket]
    base_before, override_note = apply_explicit_overrides(inp.distance_m, inp.angle_deg, inp.shot_type)
    body_mul = BODYPART_MUL[inp.body_part]
    shot_mul = SHOTTYPE_MUL[inp.shot_type]
    if inp.body_part == "Foot":
        dom = "Dominant" if inp.foot_used == inp.dominant_foot else "Non-Dominant"
        foot_dom_mul = FOOT_DOMINANCE_MUL[dom]
    else:
        foot_dom_mul = FOOT_DOMINANCE_MUL["N/A"]
    assist_mul = ASSIST_MUL[inp.assist_type]
    gk_mul = GK_MUL[inp.gk_in_line]
    pos_mul = POSITION_MUL[inp.position]
    tech_mul = TECHNIQUE_MUL[inp.technique]
    if inp.technique == "Placement" and angle_bucket == "Central" and inp.distance_m <= 12:
        tech_mul *= 1.05
    if inp.technique == "Power" and inp.distance_m >= 18:
        tech_mul *= 1.05
    raw_product = base_before * angle_mul * body_mul * shot_mul * foot_dom_mul * assist_mul * gk_mul * pos_mul * tech_mul * GAME_CONTEXT_MUL[inp.game_context]
    final_xg = max(MIN_XG, min(MAX_XG, raw_product))
    return XGBreakdown(
        base_xg=base_before,
        distance_bucket=str(inp.distance_m),
        angle_bucket=angle_bucket,
        body_part=body_mul,
        foot_dominance=foot_dom_mul,
        shot_type=shot_mul,
        assist_type=assist_mul,
        gk_positioning=gk_mul,
        player_position=pos_mul,
        technique=tech_mul,
        game_context=GAME_CONTEXT_MUL[inp.game_context],
        conditional_overrides_note=override_note,
        raw_product=raw_product,
        final_xg=final_xg
    )

# ------------------ Streamlit UI ------------------
st.title("⚽ Training & Scouting xG Model")
st.markdown("Estimate expected goals (xG) for football academy drills.")

name = st.text_input("Player Name", "John Doe")
position = st.selectbox("Player Position", ["Forward", "Midfielder", "Defender"])
dominant_foot = st.selectbox("Dominant Foot", ["Left", "Right"])
distance_m = st.slider("Distance to Goal (m)", 0.0, 40.0, 12.0)
angle_deg = st.slider("Angle Relative to Goal Center (°)", 0.0, 90.0, 30.0)
body_part = st.selectbox("Body Part Used", ["Foot", "Head", "Other"])
foot_used = st.selectbox("Foot Used", ["Left", "Right", "N/A"])
shot_type = st.selectbox("Shot Type", ["Ground", "Volley", "Header"])
assist_type = st.selectbox("Assist Type", ["Through", "Cross", "Pass", "Dribble"])
gk_in_line = st.selectbox("Goalkeeper Position", ["In Line", "Not In Line"])
technique = st.selectbox("Technique", ["Placement", "Power"])
game_context = st.selectbox("Game Context", ["Open Play", "Set Piece"])

if st.button("Calculate xG"):
    xg_input = XGInput(
        name, position, dominant_foot, distance_m, angle_deg,
        body_part, foot_used, shot_type, assist_type, gk_in_line, technique, game_context
    )
    breakdown = calculate_xg(xg_input)
    
    st.metric("Final xG", f"{breakdown.final_xg:.2f}")
    
    st.markdown("### Breakdown Multipliers")
    st.json({
        "Base xG": breakdown.base_xg,
        "Angle Multiplier": ANGLE_MUL[breakdown.angle_bucket],
        "Body Part": breakdown.body_part,
        "Foot Dominance": breakdown.foot_dominance,
        "Shot Type": breakdown.shot_type,
        "Assist Type": breakdown.assist_type,
        "GK Positioning": breakdown.gk_positioning,
        "Player Position": breakdown.player_position,
        "Technique": breakdown.technique,
        "Game Context": breakdown.game_context,
        "Overrides": breakdown.conditional_overrides_note,
        "Raw Product": breakdown.raw_product
    })
    
    # ------------------ Well-Defined Summary ------------------
    summary = (
        f"Player {xg_input.name} ({xg_input.position}, Dominant Foot: {xg_input.dominant_foot}) "
        f"took a {xg_input.shot_type} using {xg_input.body_part} "
        f"({xg_input.foot_used} foot) from {xg_input.distance_m}m at a {xg_input.angle_deg}° angle. "
        f"Assist type: {xg_input.assist_type}, Goalkeeper: {xg_input.gk_in_line}, "
        f"Technique: {xg_input.technique}, Game Context: {xg_input.game_context}. "
        f"Expected Goals (xG) for this attempt: {breakdown.final_xg*100:.1f}%."
    )
    
    st.markdown("### Summary")
    st.info(summary)
