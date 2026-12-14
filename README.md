# PDF RAG evaluator

Ask questions about a text PDF and inspect the passages behind each answer. The included demo generates a fictional campus guide. Three questions have supporting evidence and two check whether the system abstains.

## University handbook advisor

The [University Academic & Hostel Policy Advisor](university-policy-rag/README.md) supports offline answers and page citations. Run its commands and tests from `university-policy-rag/` with your own authorized copy of the handbook. The demo below runs independently from the repository root.

## Run the demo

Use Python 3.12. From the repository root on macOS or Linux, run

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp -n .env.example .env
python scripts/demo.py
python scripts/ingest_pdf.py
python scripts/configure.py
python run.py
```

Open [Streamlit](http://localhost:8501) or the [FastAPI docs](http://127.0.0.1:8000/docs). The first ingestion downloads the MiniLM model. PyMuPDF extracts page text, MiniLM embeds overlapping chunks and Chroma stores the index locally.

Gemini receives questions and selected passages for answer generation and verification. Only use documents authorized for that processing. Keep the API key in your local .env and choose a Gemini model available to your account. Without a key you can test retrieval locally. Requests requiring generation report an error.

## Evaluate

Run `python -m pytest -q` to check retrieval, citations, abstention, error handling, the API and the UI against a temporary demo PDF. Live generation is opt-in with RUN_LIVE=1 and a configured key.

After ingestion, run `python scripts/run_assessment.py` or choose Assessment in Streamlit. Review the answers, source IDs, retrieval scores and errors in assessment_results.json. The script exits nonzero if a question fails to process. It does not grade answer quality automatically.

| Demo topic | Expected evidence |
| --- | --- |
| Library loan | 21 days on page 1 |
| Bicycle parking | Beside the garden on page 2 |
| Pottery studio | Arts department on page 3 |
| Neptune and speed of light | Both return `[not found]` with no sources |

## Use another PDF

Set PDF_PATH in .env to an unlocked PDF with selectable text on every page. Run ingestion again and restart the app. Edit app/questions.py locally for a custom assessment. The tests assume the demo questions. Keep private documents, customized questions, local indexes and results out of public commits.
