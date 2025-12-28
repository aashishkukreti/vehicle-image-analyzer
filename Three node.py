import streamlit as st
import base64
from openai import OpenAI
import os
from PIL import Image
from io import BytesIO
import re

# Initialize OpenAI client using environment variable
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# ---- Page config updated name ----
st.set_page_config(
    page_title="007 Inspector ( 4 Agent AI Pipeline)",
    layout="centered"
)

# ---- Centered James Bond Icon (JPG) ----
# Make sure this filename matches your actual file name
ICON_PATH = "james_bond_icon.jpg"

if os.path.exists(ICON_PATH):
    col1, col2, col3 = st.columns([1, 2, 1])
    with col1:
        st.write("")
    with col2:
        # Previously: use_container_width=False
        st.image(ICON_PATH, width='content')
    with col3:
        st.write("")
else:
    st.write("🕵️ James Bond icon not found. Make sure 'james_bond_icon.jpg' is in the same folder as this app.")

# ---- Title updated name ----
st.title("007 Inspector ( 4 Agent AI Pipeline)")
st.write("Upload a **vehicle-related image**, and see how 4 AI agents inspect it like a secret mission 🚗🕵️")

# ---- Encode image to base64 ----
def encode_image_to_base64(image_file):
    img = Image.open(image_file).convert("RGB")
    buffered = BytesIO()
    img.save(buffered, format="JPEG")
    return base64.b64encode(buffered.getvalue()).decode("utf-8")

# ---- Draw agent flow ----
def draw_flow(active_agent="Agent1"):
    diagram = f"""
    digraph pipeline {{
        rankdir=LR;
        node [shape=box, style="rounded,filled", fontname="Arial", fontsize=12];

        guard [label="🛡️ Guardrail\\nVehicle Check", fillcolor="#e2e3e5", color="#41464b"];
        triage [label="🧭 Agent 1\\nTriage", fillcolor="#d1e7dd", color="#0f5132"];
        odo [label="⚙️ Agent 2\\nOdometer", fillcolor="#fff3cd", color="#664d03"];
        dmg [label="⚙️ Agent 3\\nDamage", fillcolor="#f8d7da", color="#842029"];
        nodmg [label="⚙️ Agent 4\\nNo Damage", fillcolor="#cff4fc", color="#055160"];

        guard -> triage [label="if vehicle"];
        triage -> odo [label="if odometer"];
        triage -> dmg [label="if damage"];
        triage -> nodmg [label="if no damage"];

        {active_agent} [style="rounded,filled,bold", fillcolor="#cfe2ff", color="#084298"];
    }}
    """
    st.graphviz_chart(diagram)

# ---- Guardrail: Vehicle image check ----
def verify_vehicle_image(image_b64):
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {
                "role": "system",
                "content": "You are a guardrail AI that ensures only vehicle-related images pass."
            },
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": (
                            "Check if this is a vehicle-related image "
                            "(vehicle exterior, interior, odometer, or damage). "
                            "Reply only 'yes' or 'no'."
                        )
                    },
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/jpeg;base64,{image_b64}"}
                    }
                ]
            }
        ],
        temperature=0
    )
    result = response.choices[0].message.content.strip().lower()
    return result == "yes"

# ---- Agent 1: Triage ----
def triage_image(image_b64):
    draw_flow("triage")
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {
                "role": "system",
                "content": "You are an image triage AI that classifies vehicle pictures."
            },
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": (
                            "Classify this image into one of the following:\n"
                            "1. 'odometer' (close-up of vehicle odometer)\n"
                            "2. 'damage' (visible vehicle damage)\n"
                            "3. 'no_damage' (vehicle with no visible damage or odometer)\n"
                            "4. 'non_vehicle' (if not a vehicle-related picture)."
                        )
                    },
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/jpeg;base64,{image_b64}"}
                    }
                ]
            }
        ],
        max_tokens=50
    )
    classification = response.choices[0].message.content.strip().lower()

    # ---- Robust regex label extraction ----
    match = re.search(r"'(odometer|damage|no_damage|non_vehicle)'", classification)
    if match:
        agent = match.group(1)
    else:
        agent = "unknown"

    # Logging handover reasoning
    if agent == "odometer":
        log = "🧭 Agent 1 decided: **Odometer Image** → handover to Agent 2"
    elif agent == "damage":
        log = "🧭 Agent 1 decided: **Damage Image** → handover to Agent 3"
    elif agent == "no_damage":
        log = "🧭 Agent 1 decided: **No Damage Image** → handover to Agent 4"
    elif agent == "non_vehicle":
        log = "🚫 Not a vehicle image. Pipeline stopped."
    else:
        log = "⚠️ Could not classify image confidently."

    return agent, log, classification

# ---- Agent 2: Odometer description ----
def generate_odometer_description(image_b64):
    draw_flow("odo")
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {
                "role": "system",
                "content": "You describe odometer pictures in a structured and concise way."
            },
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": (
                            "Write a short description for this vehicle odometer picture:\n"
                            "1. Name the vehicle body part.\n"
                            "2. Mention the odometer reading with metric in a separate line.\n"
                            "3. Begin with a 1-2 sentence summary.\n"
                            "4. Describe the odometer and its reading clearly, in under 50 words.\n"
                            "5. Use clear formatting.\n"
                            "6. Use only what is visible in the picture."
                        )
                    },
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/jpeg;base64,{image_b64}"}
                    }
                ]
            }
        ]
    )
    return response.choices[0].message.content.strip()

# ---- Agent 3: Damage description ----
def generate_damage_description(image_b64):
    draw_flow("dmg")
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {
                "role": "system",
                "content": "You describe vehicle damage clearly and precisely in markdown."
            },
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": (
                            "Describe visible vehicle damage:\n"
                            "1. Mention body part with damage.\n"
                            "2. Begin with a short (1-2 sentence) summary.\n"
                            "3. Describe severity and characteristics of the damage in markdown format.\n"
                            "4. Keep under 100 words.\n"
                            "5. Use only what is visible in the picture."
                        )
                    },
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/jpeg;base64,{image_b64}"}
                    }
                ]
            }
        ]
    )
    return response.choices[0].message.content.strip()

# ---- Agent 4: No damage ----
def generate_no_damage_description():
    draw_flow("nodmg")
    return "✅ There is no visible damage on the car. Also, no odometer is visible in the image."

# ---- Main App Flow ----
uploaded_image = st.file_uploader("📸 Upload vehicle image", type=["jpg", "jpeg", "png"])

if uploaded_image:
    # Previously: use_container_width=True
    st.image(uploaded_image, caption="Uploaded Image", width='stretch')
    st.info("🔍 Processing image through 4-agent pipeline...")

    image_b64 = encode_image_to_base64(uploaded_image)

    # Guardrail check
    if not verify_vehicle_image(image_b64):
        st.error("🚫 Upload Only vehicle picture")
        draw_flow("guard")
        st.stop()

    # Agent 1 - Triage
    st.write("### 🧠 Agent 1: Triage Decision")
    agent, log, reasoning = triage_image(image_b64)
    st.markdown(log)
    st.caption(f"Agent 1 reasoning: *{reasoning}*")

    # Handover
    if agent == "odometer":
        st.success("📤 Handover: Agent 1 ➜ Agent 2 (Odometer Analyzer)")
        st.write("### 🧩 Agent 2 Output:")
        st.write(generate_odometer_description(image_b64))
    elif agent == "damage":
        st.success("📤 Handover: Agent 1 ➜ Agent 3 (Damage Analyzer)")
        st.write("### 🧩 Agent 3 Output:")
        st.markdown(generate_damage_description(image_b64))
    elif agent == "no_damage":
        st.success("📤 Handover: Agent 1 ➜ Agent 4 (No Damage Reporter)")
        st.write("### 🧩 Agent 4 Output:")
        st.write(generate_no_damage_description())
    else:
        st.warning("⚠️ Could not determine image type confidently. Please upload a clearer vehicle image.")
