import json

import httpx
import streamlit as st

TITLE = "University Academic & Hostel Policy Advisor"
st.set_page_config(page_title=TITLE, page_icon="📖", layout="wide")
st.markdown(
    """<style>
.block-container{max-width:1120px;padding-top:3.5rem}
h1,h2,h3{letter-spacing:-.035em}
[data-testid=stSidebar]{background:#112942}
[data-testid=stSidebar] *{color:#f2f7ff}
[data-testid=stMetric]{border:1px solid #dae1ea;border-radius:16px;padding:14px 20px}
[data-testid=stMetricValue]{color:#147564}
.hero{background:linear-gradient(115deg,#112942,#12565a);padding:32px;border-radius:18px;
color:white;margin:10px 0 26px;font-size:1.1rem}
.hero strong{display:block;font:normal 2rem Georgia;margin:8px 0 14px}
.hero small{letter-spacing:.18em;color:#a9e1d4}
</style>""",
    unsafe_allow_html=True,
)


def request(path, data=None):
    try:
        response = httpx.request(
            "GET" if data is None else "POST",
            "http://127.0.0.1:8000" + path,
            json=data,
            timeout=390,
            trust_env=False,
        )
        result = response.json()
        if response.is_error:
            return {
                "error": result.get("detail", "Request failed."),
                "context": result.get("context", []),
            }
        return result
    except (httpx.HTTPError, ValueError):
        return {
            "error": "API unavailable. Start the local FastAPI service on port 8000."
        }


def display(row):
    if row.get("error"):
        st.error(row["error"])
    else:
        st.text(row["answer"])
    for cid in row.get("sources", []):
        st.caption(f"Page {int(cid.split('_')[1])}  ·  {cid}")
    for r in row.get("context", row.get("retrieved", [])):
        label = "Linked passage" if r.get("linked") else "Retrieved"
        with st.expander(
            f"{label} · Page {r['page_number']} · {r['chunk_id']} · {r['score']:.3f}"
        ):
            st.text(
                r.get(
                    "text", "Retrieval match only. See Ask a Question for the excerpt."
                )
            )


stats = request("/stats")
with st.sidebar:
    st.markdown("## Mirai  /  Advisor")
    st.caption("ACADEMIC SERVICES")
    page = st.radio(
        "Workspace",
        [
            "Dashboard",
            "Ask a Question",
            "Assessment",
            "Knowledge Base",
            "API Configuration",
        ],
    )
    st.divider()
    st.write("●  Index ready" if stats.get("ready") else "○  Index unavailable")
    st.caption("Single handbook • Local search")
    if stats.get("answer_mode"):
        st.caption(
            "Answers · "
            + ("Gemini Flash" if stats["answer_mode"] == "gemini" else "On this device")
        )
st.title(TITLE)
if stats.get("error"):
    st.error(stats["error"])
if page == "Dashboard":
    st.markdown(
        """<div class="hero"><small>STUDENT HANDBOOK</small><strong>Find the policy behind an answer.</strong>
    Ask about exams, leave, clubs or residence rules. Check each answer against the original page.</div>""",
        unsafe_allow_html=True,
    )
    for col, label, value in zip(
        st.columns(3),
        ["Pages", "Indexed passages", "ChromaDB"],
        [
            stats.get("pages", "—"),
            stats.get("chunks", "—"),
            "Ready" if stats.get("ready") else "Check index",
        ],
    ):
        col.metric(label, value)
    st.subheader("Assigned source")
    st.write(stats.get("document", "Unavailable"))
    st.caption("Local embeddings · " + stats.get("embedding", "Unavailable"))
    if stats.get("answer_mode") == "local":
        st.info(
            "Local answers are active. Your questions and the handbook stay on this device."
        )
    elif stats.get("answer_mode") == "gemini":
        st.info("Gemini mode sends the question and retrieved passages to Google.")
    st.write("When the handbook lacks evidence, the advisor returns [not found].")
elif page == "Ask a Question":
    st.subheader(page)
    if stats.get("answer_mode") == "gemini":
        st.caption(
            "Gemini mode · Your question and selected passages are sent to Google."
        )
    else:
        st.caption(
            "Local reader · Answers are drawn from the indexed handbook. Open a passage to check its wording."
        )
    history = st.session_state.setdefault("history", [])
    if history and st.button("Clear conversation"):
        history.clear()
    for q, row in history:
        st.chat_message("user").text(q)
        with st.chat_message("assistant"):
            display(row)
    sample = None
    if not history:
        examples = [
            ("Attendance", "I have 74.5% attendance. Can I sit the final?"),
            ("Medical leave", "When must I submit medical leave documents?"),
            ("Campus facilities", "What are the library opening hours?"),
            ("Student clubs", "How do I propose a new student club?"),
            ("Hostel", "What are the hostel rules?"),
        ]
        st.caption("Try a question")
        for col, (topic, example) in zip(st.columns(len(examples)), examples):
            if col.button(topic, help=example, width="stretch"):
                sample = example
    q = (
        st.chat_input("Ask about an attendance rule or leave deadline", max_chars=2000)
        or sample
    )
    if q:
        st.chat_message("user").text(q)
        with st.chat_message("assistant"):
            with st.spinner("Checking the handbook…"):
                row = request("/ask", {"question": q})
            history.append((q, row))
            st.rerun()
elif page == "Assessment":
    st.subheader("Five-question assessment")
    st.caption("Answer mode · " + stats.get("answer_mode", "unavailable"))
    questions = request("/assessment")
    if isinstance(questions, list):
        for i, q in enumerate(questions, 1):
            st.write(f"**Q{i}**  {q}")
        if st.button("Run all questions", type="primary"):
            with st.spinner("Running the assessment…"):
                st.session_state.results = request("/assessment/run", {})
        results = st.session_state.get("results")
        if isinstance(results, list):
            st.download_button(
                "Export JSON",
                json.dumps(results, indent=2),
                "assessment_results.json",
                "application/json",
            )
            for i, row in enumerate(results, 1):
                with st.container(border=True):
                    st.write(f"**Q{i}**  {row['question']}")
                    display(row)
        elif results:
            st.error(results["error"])
    else:
        st.error(questions["error"])
elif page == "Knowledge Base":
    st.subheader(page)
    st.write("Indexed" if stats.get("ready") else "Ingestion required")
    for label, k in [
        ("Document", "document"),
        ("Collection", "collection"),
        ("Pages", "pages"),
        ("Chunks", "chunks"),
        ("Embedding model", "embedding"),
        ("Dimensions", "dimension"),
        ("Last ingestion (UTC)", "indexed_at"),
    ]:
        st.write(f"**{label}**  {stats.get(k) or '—'}")
    st.caption("PDF SHA-256")
    st.code(stats.get("sha256", "Unavailable"))
    force = st.checkbox("Replace the existing collection and regenerate embeddings")
    if st.button("Rebuild index" if force else "Ingest or reuse index"):
        with st.spinner("Checking all pages…"):
            result = request("/ingest", {"rebuild": force})
        if "error" in result:
            st.error(result["error"])
        else:
            st.rerun()
else:
    st.subheader(page)
    st.write(
        "Gemini key present (access unverified)"
        if stats.get("configured")
        else "Gemini key missing or API offline"
    )
    st.write("Answer mode", stats.get("answer_mode", "—"))
    st.write("Model", stats.get("gemini_model", "—"))
    st.write(
        "In .env use ANSWER_MODE=local for PDF extraction or ANSWER_MODE=gemini for verified generation. Auto selects Gemini only if a key is present."
    )
    st.markdown(
        "Create a free-tier key in [Google AI Studio](https://aistudio.google.com/app/apikey). "
        "Set GEMINI_API_KEY in the local .env file, select a free-tier Flash model with GEMINI_MODEL and restart the backend. "
        "Do not paste secrets here. Questions and relevant handbook excerpts go to Google for generation and verification."
    )
