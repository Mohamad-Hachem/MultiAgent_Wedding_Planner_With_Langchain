from __future__ import annotations

import os
import textwrap
import time
from datetime import date, datetime, timedelta
from typing import Any

import streamlit as st
from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.messages import HumanMessage

from prompts import USER_PROMPT_FOR_MAIN_AGENT, WEDDING_PLANNER_AGENT_PROMPT


APP_TITLE = "Multi-Agent Wedding Planner"
MODEL_NAME = "gpt-5-nano"
REQUIRED_KEYS = ("OPENAI_API_KEY", "TAVILY_API_KEY")

STYLE_OPTIONS = [
    "Modern",
    "Romantic",
    "Classic",
    "Garden",
    "Minimal",
    "Luxury",
    "Cultural fusion",
    "Destination",
    "Eco-conscious",
    "Black tie",
]

PRIORITY_OPTIONS = [
    "Venue shortlist",
    "Vendor research",
    "Budget allocation",
    "Guest experience",
    "Timeline",
    "Design direction",
    "Risk management",
    "Travel logistics",
]


load_dotenv()
st.set_page_config(page_title=APP_TITLE, page_icon=None, layout="wide")


def inject_css() -> None:
    st.markdown(
        """
        <style>
        :root {
            --ink: #17202a;
            --muted: #5d6b7a;
            --line: #dce4ea;
            --panel: #ffffff;
            --surface: #f6f8fb;
            --teal: #1f7a7a;
            --coral: #bd5a4d;
            --gold: #a87922;
        }

        [data-testid="stAppViewContainer"] {
            background: var(--surface);
            color: var(--ink);
        }

        .block-container {
            max-width: 1180px;
            padding-top: 1.5rem;
            padding-bottom: 3rem;
        }

        h1, h2, h3, p, div, span, label {
            letter-spacing: 0;
        }

        .app-header {
            background: var(--panel);
            border: 1px solid var(--line);
            border-left: 6px solid var(--teal);
            border-radius: 8px;
            padding: 1.5rem 1.6rem 1.35rem;
            margin-bottom: 1.25rem;
            color: black;
        }

        .app-kicker {
            color: var(--gold);
            font-size: 0.82rem;
            font-weight: 700;
            text-transform: uppercase;
            margin-bottom: 0.3rem;
        }

        .app-title {
            color: var(--ink);
            font-size: 2.6rem;
            font-weight: 800;
            line-height: 1.05;
            margin: 0 0 0.55rem;
        }

        .app-subtitle {
            color: var(--muted);
            font-size: 1rem;
            line-height: 1.5;
            max-width: 780px;
            margin: 0;
        }

        .section-label {
            color: var(--ink);
            font-weight: 760;
            font-size: 1.05rem;
            margin: 0.25rem 0 0.6rem;
        }

        .side-panel {
            background: var(--panel);
            border: 1px solid var(--line);
            border-radius: 8px;
            padding: 1rem 1.1rem;
            margin-bottom: 1rem;
        }

        .side-panel h3 {
            color: var(--ink);
            font-size: 1rem;
            margin: 0 0 0.75rem;
        }

        .side-panel p {
            color: var(--muted);
            font-size: 0.92rem;
            line-height: 1.45;
            margin: 0 0 0.75rem;
        }

        .flow-row {
            border-top: 1px solid var(--line);
            padding: 0.68rem 0;
        }

        .flow-row:first-of-type {
            border-top: 0;
            padding-top: 0;
        }

        .flow-row strong {
            color: var(--ink);
            display: block;
            font-size: 0.92rem;
            margin-bottom: 0.15rem;
        }

        .flow-row span {
            color: var(--muted);
            display: block;
            font-size: 0.84rem;
            line-height: 1.35;
        }

        .key-row {
            align-items: center;
            border-bottom: 1px solid rgba(220, 228, 234, 0.8);
            display: flex;
            justify-content: space-between;
            padding: 0.45rem 0;
        }

        .key-row span:first-child {
            color: var(--muted);
            font-size: 0.9rem;
        }

        .badge {
            border-radius: 999px;
            font-size: 0.76rem;
            font-weight: 700;
            padding: 0.14rem 0.55rem;
        }

        .badge-ready {
            background: rgba(31, 122, 122, 0.12);
            color: var(--teal);
        }

        .badge-missing {
            background: rgba(189, 90, 77, 0.12);
            color: var(--coral);
        }

        div[data-testid="stMetric"] {
            background: var(--panel);
            border: 1px solid var(--line);
            border-radius: 8px;
            padding: 0.85rem 0.95rem;
        }

        div[data-testid="stMetric"] label {
            color: var(--muted);
        }

        div[data-testid="stMetricLabel"],
        div[data-testid="stMetricLabel"] p {
            color: var(--ink) !important;
            font-weight: 650;
        }

        div[data-testid="stMetricValue"],
        div[data-testid="stMetricValue"] div {
            color: var(--ink) !important;
        }

        div[data-testid="stMetricDelta"] {
            color: var(--muted) !important;
        }

        .result-shell {
            background: var(--panel);
            border: 1px solid var(--line);
            border-radius: 8px;
            padding: 1rem 1.1rem;
            margin-top: 0.75rem;
        }

        .empty-result {
            background: var(--panel);
            border: 1px dashed #b9c5cf;
            border-radius: 8px;
            color: var(--muted);
            padding: 1.2rem;
            text-align: center;
        }

        .stButton > button,
        .stDownloadButton > button,
        div[data-testid="stFormSubmitButton"] button {
            border-radius: 8px;
            font-weight: 700;
        }

        @media (max-width: 768px) {
            .app-title {
                font-size: 2rem;
            }

            .app-header {
                padding: 1.1rem;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def get_default_form_values() -> dict[str, Any]:
    return {
        "couple_name": "Amira and Noah",
        "wedding_location": "Chicago, Illinois",
        "wedding_date": date.today() + timedelta(days=240),
        "guest_count": 120,
        "currency": "USD",
        "budget_range": (35000, 65000),
        "ceremony_type": "Ceremony and reception",
        "wedding_styles": ["Modern", "Romantic", "Cultural fusion"],
        "planning_priorities": ["Venue shortlist", "Vendor research", "Budget allocation", "Timeline"],
        "tone": "Elegant and practical",
        "must_haves": (
            "Indoor-outdoor venue, strong vegetarian menu, live acoustic music, "
            "smooth guest transportation, and a photography-forward schedule."
        ),
        "constraints": (
            "Avoid venues more than 45 minutes from downtown. Keep the design elevated "
            "without relying on heavy floral spend."
        ),
        "traditions": (
            "Blend a short western ceremony with a family tea ceremony. Include space "
            "for speeches from both families."
        ),
    }


def load_sample_values() -> None:
    for key, value in get_default_form_values().items():
        st.session_state[key] = value


def initialize_state() -> None:
    st.session_state.setdefault("plans", [])
    for key, value in get_default_form_values().items():
        st.session_state.setdefault(key, value)


def read_streamlit_secret(name: str) -> str | None:
    try:
        value = st.secrets.get(name)
    except Exception:
        return None
    return str(value) if value else None


def hydrate_env_from_secrets() -> None:
    for key in REQUIRED_KEYS:
        if os.getenv(key):
            continue
        secret_value = read_streamlit_secret(key)
        if secret_value:
            os.environ[key] = secret_value


def apply_key_overrides(openai_key: str, tavily_key: str) -> None:
    if openai_key.strip():
        os.environ["OPENAI_API_KEY"] = openai_key.strip()
    if tavily_key.strip():
        os.environ["TAVILY_API_KEY"] = tavily_key.strip()


def key_is_ready(name: str) -> bool:
    return bool(os.getenv(name))


def render_key_badge(label: str, ready: bool) -> None:
    status_class = "badge-ready" if ready else "badge-missing"
    status_text = "Ready" if ready else "Missing"
    st.markdown(
        f"""
        <div class="key-row">
            <span>{label}</span>
            <span class="badge {status_class}">{status_text}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_header() -> None:
    st.markdown(
        """
        <div class="app-header">
            <div class="app-kicker">LangChain portfolio project</div>
            <h1 class="app-title">Multi-Agent Wedding Planner</h1>
            <p class="app-subtitle">
                A polished planning workspace that turns a couple's preferences into a
                research-backed wedding brief using one coordinating planner agent and
                two Tavily-powered research subagents.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar() -> bool:
    hydrate_env_from_secrets()

    with st.sidebar:
        st.markdown("### Runtime")
        openai_override = st.text_input("OpenAI API key", type="password", key="openai_key_override")
        tavily_override = st.text_input("Tavily API key", type="password", key="tavily_key_override")
        apply_key_overrides(openai_override, tavily_override)

        openai_ready = key_is_ready("OPENAI_API_KEY")
        tavily_ready = key_is_ready("TAVILY_API_KEY")
        render_key_badge("OpenAI", openai_ready)
        render_key_badge("Tavily", tavily_ready)

        st.divider()
        st.markdown("### Demo Controls")
        st.button("Load sample brief", use_container_width=True, on_click=load_sample_values)

        if st.button("Refresh agent clients", use_container_width=True):
            load_agent_dependencies.clear()
            st.toast("Agent clients refreshed.")

        st.divider()
        st.markdown("### Saved Runs")
        if st.session_state.plans:
            for plan in st.session_state.plans[:4]:
                st.caption(f"{plan['title']} | {plan['created_at']}")
        else:
            st.caption("No runs yet.")

    return openai_ready and tavily_ready


@st.cache_resource(show_spinner=False)
def load_agent_dependencies():
    from agents import delegate_to_subagent1, delegate_to_subagent2
    from models import openai_model

    return openai_model, [delegate_to_subagent1, delegate_to_subagent2]


def build_requirements(payload: dict[str, Any]) -> str:
    budget_low, budget_high = payload["budget_range"]
    styles = ", ".join(payload["wedding_styles"]) or "Flexible"
    priorities = ", ".join(payload["planning_priorities"]) or "Balanced planning support"

    return textwrap.dedent(
        f"""
        Couple or event name: {payload["couple_name"]}
        Wedding location: {payload["wedding_location"]}
        Target date: {payload["wedding_date"].strftime("%B %d, %Y")}
        Guest count: {payload["guest_count"]}
        Budget range: {payload["currency"]} {budget_low:,} to {budget_high:,}
        Event scope: {payload["ceremony_type"]}
        Preferred style: {styles}
        Planning priorities: {priorities}
        Planner tone: {payload["tone"]}

        Must-haves:
        {payload["must_haves"].strip() or "None specified."}

        Constraints and sensitivities:
        {payload["constraints"].strip() or "None specified."}

        Cultural, family, or ceremonial details:
        {payload["traditions"].strip() or "None specified."}

        Requested final plan:
        - Executive summary with the planning concept.
        - Venue and vendor research recommendations with clear rationale.
        - Budget allocation by category.
        - Timeline from now through wedding day.
        - Risks, tradeoffs, and open questions for the couple.
        """
    ).strip()


def get_form_payload() -> dict[str, Any]:
    keys = [
        "couple_name",
        "wedding_location",
        "wedding_date",
        "guest_count",
        "currency",
        "budget_range",
        "ceremony_type",
        "wedding_styles",
        "planning_priorities",
        "tone",
        "must_haves",
        "constraints",
        "traditions",
    ]
    return {key: st.session_state[key] for key in keys}


def render_brief_form(runtime_ready: bool) -> bool:
    st.markdown('<div class="section-label">Wedding Brief</div>', unsafe_allow_html=True)

    with st.form("wedding_brief_form"):
        st.text_input("Couple or project name", key="couple_name")

        col_a, col_b = st.columns(2)
        with col_a:
            st.text_input("Location", key="wedding_location")
            st.number_input("Guest count", min_value=10, max_value=1000, step=10, key="guest_count")
            st.selectbox("Currency", ["USD", "EUR", "GBP", "CAD", "AUD"], key="currency")

        with col_b:
            st.date_input("Target date", min_value=date.today(), key="wedding_date")
            st.selectbox(
                "Event scope",
                [
                    "Ceremony and reception",
                    "Reception only",
                    "Destination wedding",
                    "Multi-day wedding",
                    "Elopement plus celebration",
                ],
                key="ceremony_type",
            )
            st.slider(
                "Budget range",
                min_value=5000,
                max_value=250000,
                step=5000,
                key="budget_range",
            )

        st.multiselect("Style direction", STYLE_OPTIONS, key="wedding_styles")
        st.multiselect("Planning priorities", PRIORITY_OPTIONS, key="planning_priorities")
        st.selectbox(
            "Planner tone",
            ["Elegant and practical", "Luxury editorial", "Budget-conscious", "Warm and family-centered"],
            key="tone",
        )

        st.text_area("Must-haves", height=110, key="must_haves")
        st.text_area("Constraints", height=95, key="constraints")
        st.text_area("Traditions and family details", height=95, key="traditions")

        return st.form_submit_button(
            "Generate wedding plan",
            type="primary",
            use_container_width=True,
            disabled=not runtime_ready,
        )


def invoke_planner(requirements: str) -> tuple[str, float]:
    started = time.perf_counter()
    openai_model, delegation_tools = load_agent_dependencies()
    system_prompt = WEDDING_PLANNER_AGENT_PROMPT.format(requirements=requirements)
    main_agent = create_agent(
        model=openai_model,
        tools=delegation_tools,
        name="MainWeddingPlannerAgent",
        system_prompt=system_prompt,
    )
    response = main_agent.invoke({"messages": [HumanMessage(content=USER_PROMPT_FOR_MAIN_AGENT)]})
    content = response["messages"][-1].content
    return content, time.perf_counter() - started


def create_download_name(title: str) -> str:
    slug = "".join(char.lower() if char.isalnum() else "-" for char in title)
    slug = "-".join(part for part in slug.split("-") if part)
    return f"{slug[:44] or 'wedding-plan'}.md"


def save_plan(title: str, requirements: str, content: str, duration: float) -> None:
    st.session_state.plans.insert(
        0,
        {
            "title": title,
            "requirements": requirements,
            "content": content,
            "duration": duration,
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        },
    )


def render_project_snapshot() -> None:
    st.markdown(
        f"""
        <div class="side-panel">
            <h3>System Snapshot</h3>
            <div class="flow-row">
                <strong>MainWeddingPlannerAgent</strong>
                <span>Transforms the structured brief into the final planning strategy.</span>
            </div>
            <div class="flow-row">
                <strong>SubAgent1 and SubAgent2</strong>
                <span>Handle delegated research tasks through the shared web-search tool.</span>
            </div>
            <div class="flow-row">
                <strong>Tavily Search Tool</strong>
                <span>Retrieves current market information for venues, vendors, logistics, and trends.</span>
            </div>
            <div class="flow-row">
                <strong>{MODEL_NAME}</strong>
                <span>Coordinates reasoning, synthesis, and final client-ready recommendations.</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_quality_panel() -> None:
    st.markdown(
        """
        <div class="side-panel">
            <h3>Recruiter Readout</h3>
            <p>
                This interface demonstrates agent orchestration, tool calling, prompt
                templating, environment-aware deployment, and a user-facing workflow
                built around the original CLI application.
            </p>
            <p>
                The app keeps the planner usable while making the architecture easy to
                inspect during a portfolio review.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_results() -> None:
    if not st.session_state.plans:
        st.markdown(
            """
            <div class="empty-result">
                Complete the brief and run the planner to generate a client-ready wedding plan.
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    latest = st.session_state.plans[0]

    metric_a, metric_b, metric_c = st.columns(3)
    metric_a.metric("Runtime", f"{latest['duration']:.1f}s")
    metric_b.metric("Brief Words", f"{len(latest['requirements'].split()):,}")
    metric_c.metric("Saved Runs", str(len(st.session_state.plans)))

    plan_tab, requirements_tab, architecture_tab = st.tabs(["Plan", "Input Brief", "Architecture"])

    with plan_tab:
        st.markdown('<div class="result-shell">', unsafe_allow_html=True)
        st.markdown(latest["content"])
        st.markdown("</div>", unsafe_allow_html=True)
        st.download_button(
            "Download plan",
            data=latest["content"],
            file_name=create_download_name(latest["title"]),
            mime="text/markdown",
            use_container_width=True,
        )

    with requirements_tab:
        st.code(latest["requirements"], language="markdown")

    with architecture_tab:
        st.markdown(
            """
            ```text
            Streamlit UI
                -> structured wedding requirements
                -> WEDDING_PLANNER_AGENT_PROMPT
                -> MainWeddingPlannerAgent
                    -> delegate_to_subagent1(query)
                        -> SubAgent1 -> Tavily search_web
                    -> delegate_to_subagent2(query)
                        -> SubAgent2 -> Tavily search_web
                -> synthesized wedding plan
            ```
            """
        )


def handle_submission() -> None:
    payload = get_form_payload()
    requirements = build_requirements(payload)
    title = payload["couple_name"].strip() or "Wedding plan"

    with st.status("Running planner agents", expanded=True) as status:
        st.write("Preparing the main planner prompt.")
        st.write("Loading agent dependencies.")
        try:
            st.write("Delegating research and synthesizing the plan.")
            content, duration = invoke_planner(requirements)
        except Exception as exc:
            status.update(label="Planner run failed", state="error")
            st.error("The planner could not complete the run. Check API keys, quotas, and Tavily access.")
            with st.expander("Technical details"):
                st.code(str(exc))
            return

        save_plan(title=title, requirements=requirements, content=content, duration=duration)
        status.update(label="Plan ready", state="complete")


def main() -> None:
    inject_css()
    initialize_state()
    render_header()

    runtime_ready = render_sidebar()

    if not runtime_ready:
        st.warning("Add OpenAI and Tavily API keys in `.env`, Streamlit secrets, or the sidebar to run the live agents.")

    stats_a, stats_b, stats_c = st.columns(3)
    stats_a.metric("Agents", "3")
    stats_b.metric("Research Tool", "Tavily")
    stats_c.metric("Model", MODEL_NAME)

    left_col, right_col = st.columns([1.35, 0.8], gap="large")

    with left_col:
        submitted = render_brief_form(runtime_ready=runtime_ready)

    with right_col:
        render_project_snapshot()
        render_quality_panel()

    if submitted:
        handle_submission()

    st.markdown('<div class="section-label">Latest Output</div>', unsafe_allow_html=True)
    render_results()


if __name__ == "__main__":
    main()
