import os
from datetime import datetime
import pandas as pd
import streamlit as st

# ------------------------------------------------------------
# Rural Smart Drip AI - software-only hackathon MVP
# All sensor readings are simulated until hardware is connected.
# ------------------------------------------------------------

st.set_page_config(
    page_title="Rural Smart Drip AI",
    page_icon="🌱",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
      .main {background-color: #f7faf7;}
      .block-container {padding-top: 1.4rem; padding-bottom: 2rem;}
      div[data-testid="stMetric"] {
        background: #ffffff; border: 1px solid #e5eee5;
        padding: 12px; border-radius: 12px;
      }
      .small-note {color: #607060; font-size: 0.9rem;}
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("🌱 Rural Smart Drip AI")
st.subheader("Simple irrigation guidance for small farms and home gardens")
st.info(
    "DEMO MODE: Readings and irrigation actions are simulated in this app. "
    "No pump, valve, ESP32, or sensor is connected yet."
)

CROPS = {
    "Tomato": {"low": 35, "ideal": 55, "high": 75, "litres": 2.0},
    "Chilli": {"low": 35, "ideal": 55, "high": 75, "litres": 1.5},
    "Cucumber": {"low": 40, "ideal": 60, "high": 80, "litres": 2.5},
    "Spinach": {"low": 40, "ideal": 60, "high": 80, "litres": 1.2},
    "Lettuce": {"low": 40, "ideal": 60, "high": 80, "litres": 1.2},
    "Okra": {"low": 30, "ideal": 50, "high": 70, "litres": 1.8},
    "Other": {"low": 35, "ideal": 55, "high": 75, "litres": 1.5},
}

def initial_zones():
    return [
        {"name": "Tomato bed", "crop": "Tomato", "moisture": 28,
         "temperature": 31, "enabled": True, "area": 10},
        {"name": "Spinach bed", "crop": "Spinach", "moisture": 52,
         "temperature": 29, "enabled": True, "area": 6},
        {"name": "Chilli bed", "crop": "Chilli", "moisture": 38,
         "temperature": 32, "enabled": True, "area": 8},
    ]

if "zones" not in st.session_state:
    st.session_state.zones = initial_zones()
if "tank_litres" not in st.session_state:
    st.session_state.tank_litres = 500.0
if "rain_probability" not in st.session_state:
    st.session_state.rain_probability = 20
if "history" not in st.session_state:
    st.session_state.history = []
if "chat" not in st.session_state:
    st.session_state.chat = []

def recommendation(zone, rain_probability, tank_litres):
    crop = CROPS.get(zone["crop"], CROPS["Other"])
    moisture = zone["moisture"]
    if not zone["enabled"]:
        return "Zone is switched off.", "Not needed", 0.0
    if moisture >= crop["ideal"]:
        return "Soil moisture is sufficient. Check again later.", "Wait", 0.0
    if rain_probability >= 70:
        return "Rain is likely. Delay watering and check the soil again.", "Wait for rain", 0.0
    if tank_litres <= 0:
        return "Water tank is empty. Refill before irrigation.", "Refill tank", 0.0
    if moisture < crop["low"]:
        amount = crop["litres"] * max(1.0, zone["area"] / 5.0)
        return "Soil is dry. A short drip-irrigation cycle is recommended.", "Water now", amount
    return "Moisture is below the target. Use a small irrigation cycle.", "Light watering", crop["litres"] * max(0.5, zone["area"] / 10.0)

def get_groq_key():
    key = ""
    try:
        key = st.secrets.get("GROQ_API_KEY", "")
    except Exception:
        pass
    if not key:
        key = os.getenv("GROQ_API_KEY", "")
    return key

def ask_groq(question, crop, zone_summary):
    key = get_groq_key()
    if not key:
        return None, "Add GROQ_API_KEY in Streamlit Secrets to enable the AI assistant. All other app features work without it."
    try:
        from groq import Groq
        model = "openai/gpt-oss-20b"
        try:
            model = st.secrets.get("GROQ_MODEL", model)
        except Exception:
            model = os.getenv("GROQ_MODEL", model)
        client = Groq(api_key=key)
        completion = client.chat.completions.create(
            model=model,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a careful, practical agriculture helper for small-scale "
                        "farmers in rural Pakistan. Use simple language and short steps. "
                        "Give general gardening guidance, not guaranteed crop diagnoses. "
                        "Do not claim that simulated app readings are real sensor readings. "
                        "Ask the farmer to check soil and local conditions before acting."
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        f"Crop: {crop}. Current demo garden readings: {zone_summary}. "
                        f"Farmer question: {question}"
                    ),
                },
            ],
            temperature=0.4,
            max_completion_tokens=500,
        )
        answer = completion.choices[0].message.content
        return answer, None
    except Exception as exc:
        return None, (
            "The AI service could not answer. Check your API key, model access, "
            "internet connection, and Groq usage limits. Technical detail: "
            + str(exc)[:300]
        )

# Sidebar navigation and general controls
st.sidebar.title("🌿 Main menu")
page = st.sidebar.radio(
    "Choose a page",
    ["Dashboard", "Farm zones", "Irrigation planner", "AI farming assistant", "Water records", "About the project"],
)
st.sidebar.caption("Designed for a simple software demo. Hardware can be added later.")

with st.sidebar.expander("Demo settings", expanded=True):
    st.session_state.tank_litres = st.number_input(
        "Water tank level (litres)", min_value=0.0, max_value=10000.0,
        value=float(st.session_state.tank_litres), step=10.0
    )
    st.session_state.rain_probability = st.slider(
        "Chance of rain (%)", 0, 100, int(st.session_state.rain_probability)
    )
    st.caption("These are sample values. They are not live weather or tank measurements.")

total_zones = len(st.session_state.zones)
active_zones = sum(1 for z in st.session_state.zones if z["enabled"])
avg_moisture = (
    sum(z["moisture"] for z in st.session_state.zones if z["enabled"]) / active_zones
    if active_zones else 0
)
water_used = sum(float(item["litres"]) for item in st.session_state.history)

if page == "Dashboard":
    st.header("Farm dashboard")
    st.write("A quick view of your demo farm. Change the sample readings under **Farm zones**.")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Farm zones", total_zones)
    c2.metric("Active zones", active_zones)
    c3.metric("Average soil moisture", f"{avg_moisture:.0f}%")
    c4.metric("Water used in demo", f"{water_used:.1f} L")
    c5, c6 = st.columns(2)
    c5.metric("Tank level", f"{st.session_state.tank_litres:.0f} L")
    c6.metric("Rain chance (demo)", f"{st.session_state.rain_probability}%")

    st.subheader("Current zone status")
    rows = []
    for z in st.session_state.zones:
        msg, action, amount = recommendation(
            z, st.session_state.rain_probability, st.session_state.tank_litres
        )
        rows.append({
            "Zone": z["name"], "Crop": z["crop"],
            "Soil moisture": f'{z["moisture"]}%',
            "Temperature": f'{z["temperature"]} °C',
            "Suggested action": action, "Guidance": msg,
        })
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    st.caption("Crop moisture limits are illustrative starting values, not agronomic guarantees.")

elif page == "Farm zones":
    st.header("Farm zones and sample sensor readings")
    st.write("Each zone represents one crop bed or part of a small farm.")
    for index, zone in enumerate(st.session_state.zones):
        with st.expander(f'{zone["name"]} — {zone["crop"]}', expanded=True):
            a, b, c = st.columns(3)
            zone["name"] = a.text_input("Zone name", zone["name"], key=f"name_{index}")
            zone["crop"] = b.selectbox(
                "Crop", list(CROPS.keys()),
                index=list(CROPS.keys()).index(zone["crop"]) if zone["crop"] in CROPS else 0,
                key=f"crop_{index}"
            )
            zone["area"] = c.number_input(
                "Bed area (m²)", min_value=1, max_value=500,
                value=int(zone["area"]), key=f"area_{index}"
            )
            d, e, f = st.columns(3)
            zone["moisture"] = d.slider(
                "Soil moisture (%)", 0, 100, int(zone["moisture"]), key=f"moist_{index}"
            )
            zone["temperature"] = e.slider(
                "Temperature (°C)", 0, 60, int(zone["temperature"]), key=f"temp_{index}"
            )
            zone["enabled"] = f.checkbox(
                "Zone is active", value=bool(zone["enabled"]), key=f"enabled_{index}"
            )
            msg, action, amount = recommendation(
                zone, st.session_state.rain_probability, st.session_state.tank_litres
            )
            st.info(f"**Recommendation: {action}.** {msg}")
    st.divider()
    with st.form("add_zone_form"):
        st.subheader("Add a new crop zone")
        new_name = st.text_input("Zone name", placeholder="For example: Cucumber bed")
        new_crop = st.selectbox("Crop type", list(CROPS.keys()))
        new_area = st.number_input("Bed area (m²)", min_value=1, max_value=500, value=5)
        submitted = st.form_submit_button("Add zone")
        if submitted:
            if not new_name.strip():
                st.error("Please enter a zone name.")
            else:
                st.session_state.zones.append({
                    "name": new_name.strip(), "crop": new_crop, "moisture": 45,
                    "temperature": 30, "enabled": True, "area": int(new_area)
                })
                st.success("New zone added.")
                st.rerun()

elif page == "Irrigation planner":
    st.header("Irrigation planner")
    st.write("The app uses your sample soil moisture, crop type, rain chance and tank level.")
    if not st.session_state.zones:
        st.warning("Add a farm zone first.")
    else:
        selected_name = st.selectbox(
            "Select a crop zone", [z["name"] for z in st.session_state.zones]
        )
        zone = next(z for z in st.session_state.zones if z["name"] == selected_name)
        message, action, litres = recommendation(
            zone, st.session_state.rain_probability, st.session_state.tank_litres
        )
        st.subheader(f"Recommendation for {zone['name']}")
        if action in ["Water now", "Light watering"]:
            st.success(f"Suggested action: {action} — approximately {litres:.1f} litres.")
        else:
            st.warning(f"Suggested action: {action}.")
        st.write(message)
        st.caption("The amount is a demo estimate based on simple crop and bed-size assumptions.")

        if st.button("Run simulated drip irrigation", type="primary", disabled=litres <= 0):
            actual = min(float(litres), float(st.session_state.tank_litres))
            if actual <= 0:
                st.error("There is not enough water in the demo tank.")
            else:
                st.session_state.tank_litres -= actual
                zone["moisture"] = min(100, int(zone["moisture"] + min(35, actual * 5)))
                st.session_state.history.append({
                    "time": datetime.now().strftime("%Y-%m-%d %H:%M"),
                    "zone": zone["name"], "crop": zone["crop"],
                    "litres": round(actual, 2), "type": "Simulated irrigation",
                })
                st.success(
                    f"Demo complete: {actual:.1f} L added to the {zone['name']} irrigation record. "
                    "The displayed moisture and tank values were updated virtually."
                )
                st.rerun()

elif page == "AI farming assistant":
    st.header("AI farming assistant")
    st.write("Ask for simple advice about drip irrigation, crop care, water saving or hot weather.")
    st.caption("AI answers are general guidance. Confirm important decisions with local agriculture experts.")
    for message in st.session_state.chat:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
    question = st.chat_input("For example: How often should I water tomato plants?")
    if question:
        st.session_state.chat.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)
        summary = "; ".join(
            f'{z["name"]}: {z["crop"]}, moisture {z["moisture"]}%, '
            f'temperature {z["temperature"]}°C'
            for z in st.session_state.zones
        )
        with st.chat_message("assistant"):
            with st.spinner("Preparing a helpful answer..."):
                answer, error = ask_groq(
                    question,
                    ", ".join(sorted({z["crop"] for z in st.session_state.zones})) or "not specified",
                    summary or "No zones added",
                )
            if error:
                st.warning(error)
                fallback = (
                    "I cannot reach the AI service right now. For a safe first step, "
                    "check soil moisture with your hand, inspect the plants, and water "
                    "slowly near the roots rather than flooding the bed."
                )
                st.markdown(fallback)
                st.session_state.chat.append({"role": "assistant", "content": fallback})
            else:
                st.markdown(answer)
                st.session_state.chat.append({"role": "assistant", "content": answer})
    if st.button("Clear conversation"):
        st.session_state.chat = []
        st.rerun()

elif page == "Water records":
    st.header("Water use records")
    if st.session_state.history:
        history_df = pd.DataFrame(st.session_state.history)
        st.metric("Total demo water used", f"{history_df['litres'].sum():.1f} L")
        st.dataframe(history_df, use_container_width=True, hide_index=True)
        st.download_button(
            "Download water record (CSV)",
            data=history_df.to_csv(index=False).encode("utf-8"),
            file_name="rural_smart_drip_water_records.csv",
            mime="text/csv",
        )
    else:
        st.info("No simulated irrigation has been run yet. Go to Irrigation planner to try a cycle.")
    if st.button("Reset demo water records"):
        st.session_state.history = []
        st.success("Demo records cleared.")
        st.rerun()

elif page == "About the project":
    st.header("About Rural Smart Drip AI")
    st.markdown(
        """
        **The problem:** Small farmers and household growers may water crops by guesswork.
        This can waste water, take time, and make it difficult to respond to changing weather.

        **The solution:** A phone-friendly application that gives easy irrigation guidance,
        tracks estimated water use, and provides an AI farming helper.

        **Current hackathon version:** A working software demonstration with simulated readings.
        It does not control real irrigation equipment.

        **Future connection:** An ESP32 can collect readings from soil-moisture and temperature
        sensors, send them to the application, and later control a pump or solenoid valve
        through a properly designed electrical and safety system.
        """
    )
    st.subheader("Future hardware pathway")
    st.write("Soil sensor + weather data → ESP32 → secure connection → phone application → farmer decision.")
    st.warning(
        "Do not connect pumps or mains electricity directly to a microcontroller. "
        "A qualified person must design electrical protection and water-control hardware."
    )
    st.subheader("Important limitations")
    st.write(
        "- Sensor values in this demo are manually entered sample values.\n"
        "- Rain chance is manually selected, not a live forecast.\n"
        "- Crop thresholds and litre estimates are illustrative and need local agronomic validation.\n"
        "- Data is stored in the current app session; it is not a permanent farm database."
    )

st.divider()
st.markdown(
    '<p class="small-note">Rural Smart Drip AI | Hackathon software MVP | '
    'All displayed sensor and irrigation data is simulated.</p>',
    unsafe_allow_html=True,
)
