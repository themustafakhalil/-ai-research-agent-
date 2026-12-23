"""The web page (user interface). Run by Streamlit."""

import streamlit as st

from research_agent import run_research

st.set_page_config(page_title="AI Research Agent", page_icon="🔎")
st.title("🔎 AI Research Agent")
st.caption("Built with CrewAI, Groq (gpt-oss-120b), DuckDuckGo and Streamlit")


def get_api_key() -> str:
    """Read the Groq key from Streamlit secrets."""
    try:
        return st.secrets["GROQ_API_KEY"]
    except (KeyError, FileNotFoundError):
        return ""


api_key = get_api_key()
if not api_key:
    st.error("GROQ_API_KEY is missing. Add it in your app's Settings → Secrets.")
    st.stop()

with st.form("research_form"):
    topic = st.text_input(
        "Research topic",
        placeholder="Example: How is AI used in healthcare?",
        max_chars=200,
    )
    submitted = st.form_submit_button("Generate report", type="primary")

if submitted:
    if not topic.strip():
        st.warning("Please type a topic first.")
    else:
        st.session_state.pop("report", None)  # clear the old report
        try:
            with st.spinner("Searching and writing... this can take a minute or two."):
                report, sources = run_research(topic.strip(), api_key)
            st.session_state["report"] = report
            st.session_state["sources"] = sources
        except Exception as error:
            message = str(error)
            if "429" in message or "rate_limit" in message.lower():
                st.error("Groq's free limit was reached. Wait a minute and try again.")
            elif "401" in message or "invalid_api_key" in message.lower():
                st.error("Your Groq API key is not valid. Check it in Secrets.")
            else:
                st.error("Something went wrong. The details are below.")
            with st.expander("Error details"):
                st.code(message)

# Saved in session_state, so the report stays when you click a button.
if "report" in st.session_state:
    if not st.session_state["sources"]:
        st.warning("Web search returned nothing, so do not trust this report. Try again.")

    st.markdown(st.session_state["report"])
    st.download_button(
        "⬇️ Download report",
        st.session_state["report"],
        file_name="research_report.md",
        mime="text/markdown",
    )

    with st.expander(f"Links found by search ({len(st.session_state['sources'])})"):
        for source in st.session_state["sources"]:
            st.markdown(f"- [{source['title']}]({source['link']})")
