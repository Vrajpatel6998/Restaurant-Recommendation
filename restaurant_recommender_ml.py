# ========================== STREAMLIT RESTAURANT APP WITH CHAT SEARCH ==========================
import streamlit as st
import pandas as pd
from pathlib import Path
import re

# ------------------- PAGE CONFIG -------------------
st.set_page_config(
    page_title="Restaurant Recommender",
    layout="wide",
    page_icon="🍽",
)

# ------------------- CUSTOM CSS (UI UPGRADE) -------------------
st.markdown("""
    <style>

    /* Background Gradient */
    body {
        background: linear-gradient(135deg, #f8f9fa, #eef2f3);
    }

    /* Title Styling */
    .title {
        font-size: 40px !important;
        color: #FF4B4B;
        font-weight: 800;
        text-align: center;
        margin-bottom: 10px;
    }

    .subtitle {
        text-align: center;
        font-size: 20px;
        color: #333;
    }

    # /* Card Styling */
    # .card {
    #     height: 1px;
    #     border-radius: 15px;
    #     background: #FF4B4B;
    #     box-shadow: 0px 4px 15px rgba(0,0,0,0.1);
    #     margin-bottom: 20px;
    # }

    /* Buttons */
    .stButton>button {
        width: 100%;
        border-radius: 10px;
        padding: 12px;
        background-color: #FF4B4B;
        color: white;
        border: none;
        font-weight: 600;
        font-size: 16px;
        transition: 0.3s;
    }
    .stButton>button:hover {
        background-color: #E04343;
    }

    /* Dataframe Styling */
    .dataframe {
        border-radius: 10px;
        overflow: hidden;
    }

    </style>
""", unsafe_allow_html=True)

# ========================== LOAD DATA ==========================
ART_DIR = Path("ml_artifacts")
CLEAN_CSV = ART_DIR / "clean_df.csv"

df = pd.read_csv(CLEAN_CSV)
df['location'] = df['location'].astype(str).str.lower()
df['cuisines'] = df['cuisines'].astype(str).str.lower()

cost_col = "approx_cost(for two people)"

# Remove duplicate restaurants
df = df.drop_duplicates(subset=['name','location'], keep='first')

# ========================== NATURAL LANGUAGE PARSER ==========================
def parse_user_query(query):
    query = query.lower()

    # Extract Budget
    budget = None
    budget_match = re.search(r"(under|below|less than)\s*(\d+)", query)
    if budget_match:
        budget = int(budget_match.group(2))

    # Extract Area
    area = None
    for loc in df['location'].unique():
        if loc in query:
            area = loc
            break

    # Extract Cuisine
    cuisine = None
    all_cuisines = set()
    for c in df['cuisines'].dropna():
        all_cuisines.update([x.strip() for x in c.split(",")])

    for cu in all_cuisines:
        if cu.lower() in query:
            cuisine = cu
            break

    # Cheap defaults
    if "cheap" in query or "cheapest" in query or "low cost" in query:
        if not budget:
            budget = 300

    return area, cuisine, budget

# ========================== UI ==========================

st.markdown("<h1 class='title'>🍽 Restaurant Finder</h1>", unsafe_allow_html=True)
st.markdown("<p class='subtitle'>Find restaurants easily using filters or AI-powered natural language search.</p>", unsafe_allow_html=True)

st.markdown("## 🔍 Manual Filter Search")
st.markdown("<div class='card'>", unsafe_allow_html=True)

col1, col2, col3 = st.columns([1,1,1])

with col1:
    all_areas = sorted(df['location'].unique())
    area_input = st.selectbox("📍 Select Area (required)", [""] + all_areas)

with col2:
    budget_input = st.slider("💰 Max Cost for Two", 50, 5000, 500, 50)

with col3:
    top_n = st.number_input("🔢 How many results?", 1, 20, 5)

# Auto cuisine dropdown based on area
cuisine_options = []
if area_input:
    matches = df[df['location'].str.contains(area_input.lower(), na=False)]
    for c in matches['cuisines'].dropna():
        cuisine_options.extend([x.strip() for x in c.split(",")])
cuisine_options = sorted(set(cuisine_options))

cuisine = st.selectbox("🍜 Cuisine (optional)", [""] + cuisine_options)

st.markdown("</div>", unsafe_allow_html=True)

# ========================== Manual Search ==========================
st.markdown("<div class='card'>", unsafe_allow_html=True)

if st.button("🔎 Recommend Restaurants"):

    if not area_input:
        st.error("❗ Please enter an area first!")
    else:
        results = df[df['location'].str.contains(area_input.lower(), na=False)]

        if cuisine:
            results = results[results['cuisines'].str.contains(cuisine.lower(), na=False)]

        results = results[results[cost_col] <= budget_input]
        results = results.drop_duplicates(subset=['name'])

        if 'rate' in results.columns:
            results = results.sort_values(by='rate', ascending=False)

        if results.empty:
            st.warning("⚠ No restaurant found. Try different filters.")
        else:
            st.success("🍴 Top Recommendations")
            st.dataframe(results[['name','location','cuisines',cost_col,'rate']]
                         .head(top_n)
                         .reset_index(drop=True))

st.markdown("</div>", unsafe_allow_html=True)

# ========================== CHATGPT-LIKE TEXT SEARCH ==========================

st.markdown("## 💬 Smart Chat Search (Natural Language)")
st.markdown("<div class='card'>", unsafe_allow_html=True)

chat_query = st.text_input(
    "Ask anything like: *'cheapest cafe in banashankari'* or *'under 500 north indian restaurant'*"
)

if st.button("🤖 Chat Search"):

    if not chat_query:
        st.error("❗ Please enter your query.")
    else:
        area, cuisine, budget = parse_user_query(chat_query)

        st.info(f"""
        **Understanding your query:**
        - 📍 **Area:** {area}
        - 🍜 **Cuisine:** {cuisine}
        - 💰 **Budget:** {budget}
        """)

        results = df.copy()

        if area:
            results = results[results['location'].str.contains(area)]

        if cuisine:
            results = results[results['cuisines'].str.contains(cuisine.lower())]

        if budget:
            results = results[results[cost_col] <= budget]

        if 'rate' in results.columns:
            results = results.sort_values(by='rate', ascending=False)

        if results.empty:
            st.warning("⚠ No restaurants found for your query.")
        else:
            st.success("🍽 Best Matches For You")
            st.dataframe(results[['name','location','cuisines',cost_col,'rate']].head(10))

st.markdown("</div>", unsafe_allow_html=True)
