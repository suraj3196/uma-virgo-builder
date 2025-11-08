# app.py
import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import json
import os

# ========================
# CONFIG & DB
# ========================
st.set_page_config(page_title="Virgo Cup Dashboard", page_icon="Horse", layout="wide")
DB_PATH = "umamusume_virgo_cup.db"

if not os.path.exists(DB_PATH):
    st.error(f"Database not found! Please upload `{DB_PATH}` to your GitHub repo.")
    st.stop()

conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

# Load all tables
cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
TABLES = [row[0] for row in cursor.fetchall()]

# ========================
# SIDEBAR
# ========================
st.sidebar.title("Navigation")
page = st.sidebar.radio("Go to", [
    "Overview",
    "Uma Tier List",
    "Support Cards",
    "Skills by Role",
    "Decks",
    "Deck Builder",
    "Team Strategies",
    "Racetrack",
    "Aoharu Skills"
])

# ========================
# OVERVIEW
# ========================
if page == "Overview":
    st.title("Umamusume Virgo Cup Dashboard")
    st.markdown("""
    **Hanshin 1600m (Mile) – Aoharu Scenario**  
    Use the sidebar to explore:
    - Tier lists
    - Skills
    - Support cards
    - **Interactive Deck Builder**
    """)

    col1, col2 = st.columns(2)
    with col1:
        df_tier = pd.read_sql_query("SELECT tier, COUNT(*) as count FROM uma_tier_list GROUP BY tier", conn)
        fig = px.pie(df_tier, names='tier', values='count', title="Uma Tier Distribution")
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        df_stats = pd.read_sql_query("SELECT role, spd_ideal, sta_ideal, pow_ideal FROM stat_requirements", conn)
        df_melt = df_stats.melt(id_vars='role', value_vars=['spd_ideal', 'sta_ideal', 'pow_ideal'],
                                var_name='Stat', value_name='Value')
        fig = px.bar(df_melt, x='role', y='Value', color='Stat', barmode='group',
                     title="Ideal Stats by Role")
        st.plotly_chart(fig, use_container_width=True)

# ========================
# TABLE VIEWER
# ========================
def show_table(table_name, title):
    st.header(title)
    df = pd.read_sql_query(f"SELECT * FROM {table_name}", conn)
    st.dataframe(df, use_container_width=True)
    with st.expander("Export"):
        csv = df.to_csv(index=False).encode()
        st.download_button("Download CSV", csv, f"{table_name}.csv", "text/csv")

if page == "Uma Tier List":
    show_table("uma_tier_list", "Uma Tier List")

elif page == "Support Cards":
    show_table("support_cards", "Support Cards")
    df = pd.read_sql_query("SELECT * FROM support_cards", conn)
    st.subheader("Filter by Type")
    types = st.multiselect("Card Type", df['card_type'].unique())
    if types:
        st.dataframe(df[df['card_type'].isin(types)])

elif page == "Skills by Role":
    role = st.selectbox("Select Role", [
        "skills_runaway", "skills_front_runner",
        "skills_pace_chaser", "skills_late_surger", "skills_end_closer"
    ])
    show_table(role, role.replace("_", " ").title())

elif page == "Decks":
    deck_type = st.selectbox("Deck Type", [
        "runaway_decks", "front_runner_decks",
        "pace_chaser_decks", "late_surger_decks", "end_closer_decks"
    ])
    show_table(deck_type, deck_type.replace("_", " ").title())

elif page == "Team Strategies":
    show_table("team_strategies", "Team Strategies")

elif page == "Racetrack":
    show_table("racetrack_sections", "Hanshin 1600m Layout")
    st.image("https://i.imgur.com/8xY5v2J.png", caption="Hanshin 1600m Track")

elif page == "Aoharu Skills":
    show_table("aoharu_special_skills", "Aoharu Special Skills")

# ========================
# DECK BUILDER
# ========================
elif page == "Deck Builder":
    st.header("Interactive Deck Builder")
    role = st.selectbox("Build For", [
        "Runaway", "Front Runner", "Pace Chaser", "Late Surger", "End Closer"
    ])

    # Load support cards
    cards = pd.read_sql_query("SELECT name_en, rarity, card_type, training_bonus FROM support_cards", conn)
    cards['label'] = cards['name_en'] + " (" + cards['rarity'] + " " + cards['card_type'] + ")"

    # 6 slots
    slots = {}
    total_bonus = 0
    for i in range(1, 7):
        col1, col2 = st.columns([3, 1])
        with col1:
            selected = st.selectbox(f"Slot {i}", ["—"] + cards['label'].tolist(), key=f"slot_{i}")
        if selected != "—":
            card = cards[cards['label'] == selected].iloc[0]
            slots[i] = card.to_dict()
            # Estimate bonus (simplified)
            bonus = 12 if card['rarity'] == 'SSR' else 6
            bonus += 3 if 'Mile' in card['training_bonus'] else 0
            total_bonus += bonus
        with col2:
            st.write(f"**+{bonus if selected != '—' else 0}**")

    st.markdown(f"### Total Race Bonus: **{total_bonus}**")

    if total_bonus >= 50:
        st.success("A-Finals Ready!")
    elif total_bonus >= 35:
        st.warning("Solid B-Finals")
    else:
        st.info("Needs more SSR/Mile bonus")

    # Skill summary
    if slots:
        st.subheader("Skills in Deck")
        skill_list = []
        for slot, card in slots.items():
            skills = json.loads(card.get('key_skills', '[]'))
            skill_list.extend(skills)
        skill_df = pd.DataFrame(skill_list, columns=["Skill"])
        st.dataframe(skill_df)

    # Export deck
    if st.button("Export Deck as JSON"):
        deck_data = {
            "role": role,
            "total_bonus": total_bonus,
            "slots": {k: v['name_en'] for k, v in slots.items()}
        }
        st.json(deck_data)
        st.download_button("Download JSON", json.dumps(deck_data), "deck.json", "application/json")

# ========================
# FOOTER
# ========================
st.sidebar.markdown("---")
st.sidebar.caption("Built with Streamlit • Data from Virgo Cup DB")