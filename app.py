import os
from datetime import datetime

import streamlit as st
from dotenv import load_dotenv
from groq import Groq
from hindsight_client import Hindsight

load_dotenv()

st.set_page_config(
    page_title="Fitness Content Strategy Agent",
    page_icon="💪",
    layout="wide"
)

BANK_ID = "social-media-agent"


def get_secret(name):
    value = os.getenv(name)
    if value:
        return value
    try:
        return st.secrets.get(name)
    except Exception:
        return None


def init_clients():
    groq_key = get_secret("GROQ_API_KEY")
    hindsight_key = get_secret("HINDSIGHT_API_KEY")
    if not groq_key or not hindsight_key:
        return None, None, "Missing API keys. Add GROQ_API_KEY and HINDSIGHT_API_KEY to your .env file (see .env.example)."
    try:
        groq_client = Groq(api_key=groq_key)
        memory_client = Hindsight(base_url="https://api.hindsight.ai", api_key=hindsight_key)
        return groq_client, memory_client, None
    except Exception as e:
        return None, None, f"Could not start the app clients: {e}"


def recall_texts(memory_client, query, budget="mid", tags=None, max_tokens=4096):
    try:
        response = memory_client.recall(
            bank_id=BANK_ID,
            query=query,
            budget=budget,
            max_tokens=max_tokens,
            tags=tags,
            tags_match="any",
        )
        results = getattr(response, "results", None) or []
        texts = []
        for item in results:
            text = getattr(item, "text", None)
            if text:
                texts.append(text.strip())
        return texts
    except Exception:
        return []


def format_memory_list(items, empty_message):
    if not items:
        return f"- {empty_message}"
    return "\n".join([f"- {item}" for item in items])


def remember(memory_client, content, context, tags=None, document_id=None, metadata=None):
    memory_client.retain(
        bank_id=BANK_ID,
        content=content,
        context=context,
        tags=tags or [],
        document_id=document_id,
        metadata=metadata or {},
    )


st.title("💪 AI Social Media Content Strategy Agent")
st.write(
    "This agent creates fitness content strategies and learns from every interaction using Hindsight memory."
)

groq_client, memory, setup_error = init_clients()
if setup_error:
    st.error(setup_error)
    st.stop()

if "latest_strategy" not in st.session_state:
    st.session_state.latest_strategy = ""
if "latest_inputs" not in st.session_state:
    st.session_state.latest_inputs = {}
if "memory_used" not in st.session_state:
    st.session_state.memory_used = {}

with st.sidebar:
    st.header("Creator profile (memory)")
    st.caption("Save this so the agent remembers your brand voice and preferences.")
    creator_name = st.text_input("Creator/brand name", placeholder="Example: FitWithMaya")
    creator_type = st.selectbox(
        "Fitness niche",
        ["Weight Loss", "Muscle Building", "Yoga", "Nutrition", "General Fitness"],
    )
    audience = st.text_input("Target audience", placeholder="Example: Beginners aged 18-30")
    brand_voice = st.text_area(
        "Brand voice / style",
        placeholder="Example: Friendly, motivating, simple words, no harsh diet talk",
    )
    content_preferences = st.text_area(
        "Content preferences",
        placeholder="Example: Reels + carousels, home workouts, low-budget tips, include CTA",
    )
    goal = st.selectbox(
        "Main goal",
        ["Grow followers", "Increase engagement", "Get clients", "Build personal brand"],
    )

    if st.button("Save profile to memory", use_container_width=True):
        if not creator_name or not audience or not brand_voice:
            st.warning("Please fill in creator name, audience, and brand voice before saving.")
        else:
            try:
                remember(
                    memory,
                    content=(
                        f"Creator profile: Name: {creator_name}. Niche: {creator_type}. "
                        f"Audience: {audience}. Goal: {goal}. Brand voice: {brand_voice}. "
                        f"Preferences: {content_preferences or 'Not specified'}."
                    ),
                    context="creator_profile",
                    tags=["profile", "brand_voice", "preferences", creator_type.lower().replace(" ", "_")],
                    document_id=f"profile-{creator_name.strip().lower().replace(' ', '-')}",
                    metadata={
                        "type": "creator_profile",
                        "creator_name": creator_name,
                        "niche": creator_type,
                        "audience": audience,
                        "goal": goal,
                    },
                )
                st.success("Profile saved to Hindsight memory.")
            except Exception as e:
                st.error(f"Could not save profile to memory: {e}")

st.divider()

col_main, col_memory = st.columns([2, 1])

with col_main:
    st.subheader("Create a new strategy")
    topic = st.text_area(
        "What content do you want ideas for?",
        placeholder="Example: Beginner home workouts for busy students",
    )
    platform = st.selectbox("Platform focus", ["Instagram", "YouTube Shorts", "TikTok", "Mixed"])

    generate = st.button("Generate content strategy", type="primary")

    if generate:
        if not audience or not topic:
            st.warning("Please fill in your target audience and content topic.")
        else:
            with st.spinner("Looking up memory and creating your strategy..."):
                try:
                    profile_memories = recall_texts(
                        memory,
                        query=f"creator profile brand voice preferences niche {creator_type} audience {audience}",
                        budget="mid",
                        tags=["profile", "brand_voice", "preferences"],
                    )
                    topic_memories = recall_texts(
                        memory,
                        query=f"fitness content topics already covered for {creator_type} {audience} {topic}",
                        budget="mid",
                        tags=["topics_covered", "generated_strategy"],
                    )
                    feedback_memories = recall_texts(
                        memory,
                        query=f"content performance feedback what worked what did not work {creator_type} {audience}",
                        budget="mid",
                        tags=["feedback", "performance"],
                    )

                    st.session_state.memory_used = {
                        "profile": profile_memories[:3],
                        "topics": topic_memories[:5],
                        "feedback": feedback_memories[:3],
                    }

                    memory_context = f"""
CREATOR PROFILE / BRAND VOICE (remembered):
{format_memory_list(profile_memories[:3], "No saved profile yet.")}

TOPICS / IDEAS ALREADY COVERED (avoid repeating):
{format_memory_list(topic_memories[:5], "No past topics found yet.")}

PAST FEEDBACK / PERFORMANCE (use what worked):
{format_memory_list(feedback_memories[:3], "No feedback saved yet.")}
""".strip()

                    prompt = f"""
You are an expert social media strategist for fitness creators.

Use the remembered context below so the strategy feels personal and improves over time.
Do NOT repeat topics/ideas that were already covered. Adapt to the brand voice and audience.
If feedback shows something worked, do more of it. If something did not work, avoid it.

CREATOR INPUT (this request):
- Creator name: {creator_name or "Not provided"}
- Niche: {creator_type}
- Audience: {audience}
- Goal: {goal}
- Brand voice: {brand_voice or "Not provided"}
- Preferences: {content_preferences or "Not provided"}
- Platform focus: {platform}
- Content topic/request: {topic}

REMEMBERED MEMORY:
{memory_context}

Create:
1. Five engaging content ideas (fresh, not repeats).
2. Three attention-grabbing hooks.
3. One Instagram caption in the creator's brand voice.
4. Relevant hashtags.
5. A simple 7-day content plan.
6. A short "How this used memory" section (2-4 bullets) explaining how you used profile, avoided repeats, and used feedback.

Make the advice practical, specific, and easy for a beginner creator to follow.
""".strip()

                    response = groq_client.chat.completions.create(
                        model="openai/gpt-oss-120b",
                        messages=[{"role": "user", "content": prompt}],
                        temperature=0.7,
                    )

                    result = response.choices[0].message.content
                    st.session_state.latest_strategy = result
                    st.session_state.latest_inputs = {
                        "creator_name": creator_name,
                        "creator_type": creator_type,
                        "audience": audience,
                        "goal": goal,
                        "brand_voice": brand_voice,
                        "content_preferences": content_preferences,
                        "platform": platform,
                        "topic": topic,
                        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    }

                    created_at = st.session_state.latest_inputs["created_at"]
                    remember(
                        memory,
                        content=(
                            f"Generated strategy on {created_at}. Niche: {creator_type}. Audience: {audience}. "
                            f"Goal: {goal}. Platform: {platform}. Topic requested: {topic}. "
                            f"Strategy summary/output: {result}"
                        ),
                        context="generated_strategy",
                        tags=["generated_strategy", "topics_covered", creator_type.lower().replace(" ", "_")],
                        document_id=f"strategy-{datetime.now().strftime('%Y%m%d%H%M%S')}",
                        metadata={
                            "type": "generated_strategy",
                            "niche": creator_type,
                            "audience": audience,
                            "goal": goal,
                            "platform": platform,
                            "topic": topic,
                            "created_at": created_at,
                        },
                    )
                    remember(
                        memory,
                        content=(
                            f"Topic covered on {created_at}: {topic} (niche: {creator_type}, audience: {audience}, platform: {platform})."
                        ),
                        context="topics_covered",
                        tags=["topics_covered", creator_type.lower().replace(" ", "_")],
                        metadata={"type": "topic_covered", "topic": topic, "niche": creator_type},
                    )

                    st.success("Strategy generated and saved to Hindsight memory.")

                except Exception as e:
                    st.error(f"Something went wrong while generating the strategy: {e}")

    if st.session_state.latest_strategy:
        st.subheader("Your content strategy")
        st.markdown(st.session_state.latest_strategy)

        st.subheader("Feedback (helps the agent learn)")
        st.caption("Save what worked or did not work. The next strategy will use this feedback.")
        feedback_rating = st.selectbox("How did this strategy perform?", ["Not used yet", "Good", "Average", "Poor"])
        performance_notes = st.text_area(
            "Performance / feedback notes",
            placeholder="Example: The reel hook got good views, but the caption was too long.",
        )
        if st.button("Save feedback to memory"):
            if feedback_rating == "Not used yet" and not performance_notes.strip():
                st.warning("Please choose a rating or write feedback notes.")
            else:
                try:
                    inputs = st.session_state.latest_inputs
                    remember(
                        memory,
                        content=(
                            f"Feedback on strategy. Rating: {feedback_rating}. Notes: {performance_notes or 'No notes'}. "
                            f"Topic: {inputs.get('topic', topic)}. Niche: {inputs.get('creator_type', creator_type)}. "
                            f"Audience: {inputs.get('audience', audience)}. Goal: {inputs.get('goal', goal)}."
                        ),
                        context="performance_feedback",
                        tags=["feedback", "performance", inputs.get("creator_type", creator_type).lower().replace(" ", "_")],
                        metadata={
                            "type": "feedback",
                            "rating": feedback_rating,
                            "topic": inputs.get("topic", topic),
                            "niche": inputs.get("creator_type", creator_type),
                        },
                    )
                    st.success("Feedback saved to memory. The next strategy will use it.")
                except Exception as e:
                    st.error(f"Could not save feedback: {e}")

with col_memory:
    st.subheader("Memory used (proof)")
    st.caption("This shows what the agent remembered before generating the latest strategy.")
    used = st.session_state.memory_used
    if not used:
        st.info("Generate a strategy to see which memories were used.")
    else:
        st.markdown("**Profile / brand voice remembered**")
        st.markdown(format_memory_list(used.get("profile", []), "No profile memory found yet."))
        st.markdown("**Past topics / ideas (to avoid repeats)**")
        st.markdown(format_memory_list(used.get("topics", []), "No past topics found yet."))
        st.markdown("**Feedback / performance remembered**")
        st.markdown(format_memory_list(used.get("feedback", []), "No feedback found yet."))

    st.divider()
    st.subheader("Memory dashboard")
    if st.button("Refresh memory view"):
        st.session_state["refresh_memory"] = True

    try:
        profile_preview = recall_texts(memory, "creator profile brand voice preferences", budget="low", tags=["profile", "brand_voice", "preferences"], max_tokens=2048)
        topics_preview = recall_texts(memory, "topics already covered content ideas", budget="low", tags=["topics_covered"], max_tokens=2048)
        feedback_preview = recall_texts(memory, "performance feedback ratings what worked", budget="low", tags=["feedback", "performance"], max_tokens=2048)
    except Exception as e:
        profile_preview, topics_preview, feedback_preview = [], [], []
        st.warning(f"Could not load memory dashboard: {e}")

    with st.expander("Saved profile / brand voice", expanded=True):
        st.markdown(format_memory_list(profile_preview[:3], "No profile saved yet."))
    with st.expander("Topics already covered", expanded=False):
        st.markdown(format_memory_list(topics_preview[:8], "No topics saved yet."))
    with st.expander("Feedback / performance history", expanded=False):
        st.markdown(format_memory_list(feedback_preview[:5], "No feedback saved yet."))

st.divider()
st.caption(
    "Tip: Save a profile, generate a strategy, add feedback, then generate again. The 'Memory used' panel shows how the agent learns."
)
