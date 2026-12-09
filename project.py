"""
Manhattan Coffee Shop Inspection Explorer

Student: Despina Roumeliotis
Course: CS230
Section: 6

Dataset: manhattan_coffee_shop_violations.xlsx

Description:
This dashboard is designed to help Manhattan residents or tourists find a coffee shop that meets their preferences on grade, inspection score, and violation history.

LLM Used: Gemini
References: Streamlit, Pandas, Matplotlib, and PyDeck documentation.

App URL: https://manhattan-coffee-shop-project.streamlit.app/
"""

import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import pydeck as pdk


# Read Excel file
df = pd.read_excel("manhattan_coffee_shop_violations.xlsx", sheet_name="in")



# Clean the data
df["dba_clean"] = (df["dba"].fillna("UNKNOWN").astype(str).str.strip().str.upper())
df["zip_clean"] = pd.to_numeric(df["zipcode"], errors="coerce").apply(lambda x: f"{int(x):05d}" if pd.notna(x) else "Missing")
df["grade_clean"] = (df["grade"].fillna("MISSING").astype(str).str.strip().str.upper())
df["score_num"] = pd.to_numeric(df["score"], errors="coerce")
df["year"] = pd.to_datetime(df["inspection_date"], errors="coerce").dt.year
df["is_critical"] = df["critical_flag"] == "Critical"
df["violation_clean"] = (df["violation_description"].fillna("No description recorded").astype(str).str.strip())

# Project Title
st.title("Manhattan Coffee Shop Inspection Explorer")
st.write("Explore NYC inspection scores, violations, grades, and locations for Manhattan coffee shops.")
st.write("This dashboard is designed to help Manhattan residents or tourists find a coffee shop that meets their preferences on grade, inspection score, and violation history.")

# Sidebar Filters
st.sidebar.header("Filter Your Coffee Search")
zip_options = ["All Manhattan"] + sorted(z for z in df["zip_clean"].unique() if z != "Missing")
selected_zip = st.sidebar.selectbox("Select ZIP Code", zip_options)
shop_query = st.sidebar.text_input("Search Coffee Shop Name").upper()
severity = st.sidebar.radio("Violation Severity", ["All", "Critical", "Not Critical"])
max_score = int(df["score_num"].dropna().max())
score_limit = st.sidebar.slider("Maximum Inspection Score", 0, max_score, max_score)

# Filter Data
filtered = df[df["score_num"].isna() | (df["score_num"] <= score_limit)].copy()
if selected_zip != "All Manhattan":
    filtered = filtered[filtered["zip_clean"] == selected_zip]
if shop_query:
    filtered = filtered[filtered["dba_clean"].str.contains(shop_query, na=False)]
if severity == "Critical":
    filtered = filtered[filtered["critical_flag"] == "Critical"]
elif severity == "Not Critical":
    filtered = filtered[filtered["critical_flag"] == "Not Critical"]

GRADE_DETAILS = {
    "A": {"label": "Grade A (0–13 pts)", "color": "#F48FB1", "meaning": "Lowest violation score range.",},
    "B": {"label": "Grade B (14–27 pts)", "color": "#CE93D8", "meaning": "Moderate violation score range.",},
    "C": {"label": "Grade C (28+ pts)", "color": "#AD1457", "meaning": "Higher violation score range.",},
    "N": {"label": "Grade N (Pending)", "color": "#BA68C8", "meaning": "Initial inspection; grade pending.",},
    "Z": {"label": "Grade Z (Pending)", "color": "#EC407A", "meaning": "Re-inspection pending review.",}, 
    "MISSING": {"label": "No Grade Listed", "color": "#6A1B9A", "meaning": "Administrative or ungraded visit.",},
    }

# Check for Empty Data
if filtered.empty:
    st.warning("No coffee shops match your filters. Try changing your ZIP code, search, or inspection score.")
else:
    # Summary Statistics
    st.subheader("Coffee Shop Statistics")
    col1, col2, col3 = st.columns(3)
    col1.metric("Matching Records", f"{len(filtered):,}")
    col2.metric("Unique Coffee Shops",f"{filtered['camis'].nunique():,}")
    average_score = filtered["score_num"].mean()
    col3.metric("Average Inspection Score", round(average_score, 1) if pd.notna(average_score) else "N/A")
    st.caption("Each record represents an inspection, not necessarily a different coffee shop. A shop may have multiple inspections.")
    st.write("Lower inspection scores generally indicate fewer violation points. However, an inspection score alone does not provide a complete picture of a coffee shop's overall quality.")

    # Questions This Dashboard Explores, Entry 2 on Worksheet 1
    #How many total inspection records and coffee shops are in the file?
    #    How many violations are marked "Critical" versus "Not Critical"?
    #   What do the inspection scores look like? '''
    
    st.subheader("Questions We Are Exploring")
    st.write("1. Which violations occur most frequently at Manhattan coffee shops?")
    st.write("2. How do average inspection scores differ between grades?")
    st.write("3. How do inspection results change across ZIP codes and coffee shops?")

    # Interactive Question Section
    st.divider()
    st.header("Frequently Asked Questions")
    st.write("Choose a question from the dropdown menu to explore the inspection data.")

    question = st.selectbox("What would you like to find out?",["Which violation is most common?", "What is the average score for a specific grade?", "Which coffee shops have the most inspections?"])

    # Question 1: Most Common Violation
    if question == "Which violation is most common?":
        question_zip = st.selectbox("Which ZIP code would you like to explore?",["All ZIP codes"] + sorted(filtered["zip_clean"].unique()))
        question_data = filtered.copy()
        if question_zip != "All ZIP codes":
            question_data = question_data[question_data["zip_clean"] == question_zip]
        violation_counts = (question_data["violation_clean"].value_counts())
        if not violation_counts.empty:
            st.success("Most Common Violation: " + violation_counts.index[0])
            st.write("Number of records:", int(violation_counts.iloc[0]))
        else:
            st.info("No violation information is available.")

    # Question 2: Average Score by Grade
    elif question == "What is the average score for a specific grade?":
        grade_options = sorted(filtered["grade_clean"].unique())
        selected_grade = st.selectbox("Which inspection grade would you like to explore?", grade_options) 

        grade_data = filtered[(filtered["grade_clean"] == selected_grade) & (filtered["score_num"].notna())]
        if not grade_data.empty:
            grade_average = grade_data["score_num"].mean()
            st.success("Average inspection score for Grade " + selected_grade + ": " + str(round(grade_average, 2)))
            st.write(GRADE_DETAILS.get(selected_grade, GRADE_DETAILS["MISSING"])["meaning"])
            st.write("Number of inspections:", len(grade_data))
        else:
            st.info("No inspection scores are available for this grade.")


    # Question 3: Coffee Shops with Most Inspections
    elif question == "Which coffee shops have the most inspections?":
        shop_zip = st.selectbox("Which ZIP code would you like to explore?", ["All ZIP codes"] + sorted(filtered["zip_clean"].unique()), key="shop_zip")
        shop_data = filtered.copy()

        if shop_zip != "All ZIP codes": shop_data = shop_data[shop_data["zip_clean"] == shop_zip]
        shop_counts = (shop_data.groupby("dba_clean").size().sort_values(ascending=False).head(5))

        if not shop_counts.empty:
            st.write("Top 5 Coffee Shops by Number of Inspections")
            shop_results = pd.DataFrame({"Coffee Shop": shop_counts.index, "Number of Inspections": shop_counts.values})

            st.dataframe(shop_results, use_container_width=True, hide_index=True)
        else:
            st.info("No coffee shop inspection records are available.")

    # Bar Chart 1: Most Common Violations, Entry 1 on Worksheet 1
            #Code not used from AI
        #st.subheader("Most Common Coffee Shop Violations")

         #   top6 = df["violation_description"].dropna().astype(str).str.strip().value_counts().head(6)
         #   wrapped_labels = ["\n".join(textwrap.wrap(desc, width=65)) for desc in top6.index]

         #   fig, ax = plt.subplots(figsize=(7.5, 4.2))
         #   ax.barh(wrapped_labels[::-1], top6.values[::-1], color="steelblue")
         #  ax.tick_params(axis="y", labelsize=6.5)
         #  ax.tick_params(axis="x", labelsize=7.5)
         #  ax.set_title("Top 6 Coffee Shop Violations", fontsize=9.5)
         #  ax.set_xlabel("Number of Violations", fontsize=8)
         #  ax.set_ylabel("Violation Type", fontsize=8)
         #  ax.grid(axis="x", linestyle="--", alpha=0.4)
         #  fig.subplots_adjust(left=0.52, right=0.96, top=0.90, bottom=0.14)

         #  st.pyplot(fig)
    st.divider()
    st.subheader("Most Common Coffee Shop Violations")

    stats = filtered["violation_clean"].value_counts().head(6)

    # Create shorter, unique labels
    labels = []
    for i, v in enumerate(stats.index):
        words = v.split()
        short_name = " ".join(words[:5])
        labels.append("Violation " + str(i + 1) + ": " + short_name)

    fig, ax = plt.subplots(figsize=(12, 6))

    ax.barh(labels[::-1], stats.values[::-1], color="#E78AC3", height=0.6)
    ax.set_title("Top 6 Coffee Shop Violations", fontsize=16)
    ax.set_xlabel("Number of Violations", fontsize=12)
    ax.set_ylabel("Violation Type", fontsize=12)
    ax.tick_params(axis="y", labelsize=10)
    ax.tick_params(axis="x", labelsize=11)
    ax.grid(axis="x", linestyle="--", alpha=0.4)
        
    plt.tight_layout()

    st.pyplot(fig, use_container_width=True)
   
# Display full violation descriptions, worksheet 2, error 1

#fixing mojibake/weird characters
# ---  AI VERSION (commented out for revision trail) ---
# def clean_violation_text_ai(raw_series):
#     cleaned_list = []
#     replacements = [("â€œ", '"'), ("â€", '"'), ("â€™", "'"), ("â€“", "-"), ("â€”", "-")]
#     for item in raw_series:
#         if pd.isna(item):
#             text = "No description recorded"
#         else:
#             text = str(item).strip()
#             for bad, good in replacements:
#                 text = text.replace(bad, good)
#         cleaned_list.append(text)
#     return pd.Series(cleaned_list, index=raw_series.index)

# my version
def clean_violation_text(series):
    # Step 1: Fill missing cells and trim extra spaces
    text = series.fillna("No description recorded").astype(str).str.strip()
    # Step 2: Fix broken apostrophes, quotes, and dashes from Excel encoding
    for bad, good in [("â€™", "'"), ("â€œ", '"'), ("â€", '"'), ("â€“", "-"), ("â€”", "-")]:
        text = text.str.replace(bad, good, regex=False)
    return text
# Display full violation descriptions
st.caption("Full descriptions of the six most common violations:")

full_descriptions = clean_violation_text(pd.Series(stats.index)).tolist()

details = pd.DataFrame({
    "Violation": [f"Violation {i+1}" for i in range(len(stats))],
    "Full Description": full_descriptions,
    "Number of Violations": stats.values
})

st.dataframe(details, use_container_width=True, hide_index=True)
# Bar Chart 2: Average Score by Grade
st.divider()
st.subheader("Average Inspection Score by Grade")

grade_stats = (filtered.dropna(subset=["score_num"]).groupby("grade_clean")["score_num"].mean().sort_values())

if not grade_stats.empty:
    fig2, ax2 = plt.subplots(figsize=(8, 5))
    bar_colors = [GRADE_DETAILS.get(g, GRADE_DETAILS["MISSING"])["color"] for g in grade_stats.index]
    ax2.bar(grade_stats.index, grade_stats.values, color=bar_colors)
    ax2.set_title("Average Inspection Score by Grade", fontsize=15)
    ax2.set_xlabel("Inspection Grade")
    ax2.set_ylabel("Average Score (Points)")
    ax2.grid(axis="y", linestyle="--", alpha=0.4)

    plt.tight_layout()
    st.pyplot(fig2, use_container_width=True)

else:
    st.info("No numeric inspection scores are available for this selection.")


# Customized Map, Entry 2 on Worksheet 1
    #Code not used from AI
    #view_state = pdk.ViewState(latitude=0.0, longitude=-30.0,  zoom=3,)
     #       layer = pdk.Layer("ScatterplotLayer", data=df, get_position="[lat, lon]",  get_radius=150, get_color=[0, 100, 200], pickable=False,)
     #       deck = pdk.Deck(map_style=None,initial_view_state=view_state, layers=[layer],)
     #       st.pydeck_chart(deck)
st.divider()

st.subheader("Manhattan Coffee Shop Map")

map_df = filtered.copy()

map_df["latitude"] = pd.to_numeric(map_df["latitude"], errors="coerce")

map_df["longitude"] = pd.to_numeric(map_df["longitude"], errors="coerce")

map_df = map_df.dropna(subset=["latitude", "longitude"])

if map_df.empty:
    st.info("No map locations are available.")
else:

    # Center map over Manhattan
    view_state = pdk.ViewState(latitude=40.7580, longitude=-73.9855, zoom=11, pitch=0)

    # Coffee Shop Locations
    layer1 = pdk.Layer("ScatterplotLayer", data=map_df, get_position="[longitude, latitude]", get_radius=55, get_color=[231, 84, 155], pickable=True)

    # Map Tool Tips
    tool_tip = {"html": "<b>{dba_clean}</b><br/>" "ZIP: {zip_clean}<br/>" "Grade: {grade_clean}<br/>" "Score: {score_num}", "style": {"backgroundColor": "#E78AC3", "color": "white"}}
    map = pdk.Deck(map_style=None, initial_view_state=view_state, layers=[layer1], tooltip=tool_tip)

    st.pydeck_chart(map, height=600, use_container_width=True)

# Final Note
st.divider()
st.caption(
    "Data source: NYC Department of Health and Mental Hygiene. Inspection results represent recorded inspection information and should not be treated as a guarantee of current conditions.")
