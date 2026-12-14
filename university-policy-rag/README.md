# University Academic & Hostel Policy Advisor

A local, single-handbook RAG application. Students ask about rules whose exceptions, deadlines and eligibility requirements are easy to confuse. Only matching excerpts from the assigned Mirai PDF can support a response. Unsupported questions return exactly `[not found]` with no citations. An unavailable service is an error.

## Verified delivery status

Python 3.12.14 on macOS arm64. Installed 128 packages from local caches. Dependency check passed. All 50 pages contained extractable text. No OCR pages. PyMuPDF produced 144 overlapping chunks, with 144 normalized 384-dimensional vectors. Every stored chunk and page number matched the extraction. Removing the overlaps reconstructed each cleaned page. A fresh process reused the unchanged Chroma collection and original ingestion timestamp.

- SHA-256 of the tested PDF is `cef40306bef214e7f3b5e2a82f19a33f9993b8be226072611bce3c9a5ae3a456`.
- Collection `mirai_handbook` uses local cosine search. Ingestion timestamp was 2026-12-14 07:04:14 UTC.
- 60 tests passed, 1 opt-in live test skipped. Seven third-party SWIG deprecation warnings. TestClient exercised all six routes. Streamlit AppTest exercised all five views, chat submission and assessment using the real in-process API and local retrieval.
- Service launch was attempted. The execution sandbox refused both loopback sockets. Uvicorn reached application startup. Streamlit reached its server bind step. No interactive browser verification or screenshots were possible. The screenshots directory is reserved for genuine captures.
- Gemini generation remains unverified. No project key was installed, and the environment could not resolve the Google API host. The model setting is a candidate alias, not an assertion of account availability or free quota.
- Local-only deployment. No hosted service or billing change.

## Start on the prepared Mac

For immediate offline chat, double-click **Ask.command** on this Mac or run `./Ask.command` in the prepared project directory. Type `/sources` for full excerpts or `/quit` to exit. For a single question use `python scripts/ask.py --mode local "What are the hostel rules?"`.

The default `ANSWER_MODE=auto` selects Gemini when a key is present and local extraction otherwise. Set `ANSWER_MODE=local` for private offline answers or `ANSWER_MODE=gemini` for strict API use. API errors never trigger an unannounced mode change. The local reader groups repeated search hits, reconstructs pages from linked passages, and cites the chunks covering each answer. It uses decimal comparisons on extracted bands and selects policy paragraphs. Unusual phrasing or other layouts may require Gemini or manual review.

For the web interface run `./Start.command` in Terminal. It checks or creates the index, prompts privately for a key if absent and starts both services. Press Return to leave the key blank for local answers. Stop with Control-C. On a fresh installation, follow the steps below first.

## Installation on a new machine

Use Python 3.12 (tested) or a compatible 3.11 environment. The source archive intentionally excludes the confidential PDF, environment, local database and model cache. Place the original PDF at `data/mirai_academic_and_hostel_handbook_50p.pdf`. Only use this authorized document. Do not commit or redistribute it.

macOS or Linux, with python3 pointing to the selected interpreter:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp -n .env.example .env
chmod 600 .env
```

Windows PowerShell:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

The first install and MiniLM download need network access unless cached. Keep the environment private. To obtain a key, open [Google AI Studio](https://aistudio.google.com/app/apikey), sign in with an eligible account and create a key for a project with free quota and no billing. Revoke exposed keys. Run `python scripts/configure.py` to save a new key through hidden terminal input, or set GEMINI_API_KEY in .env locally. Never send the key in chat, put it in source, or pass it on a command line.

Choose a Flash model listed for that account under GEMINI_MODEL. The default is gemini-flash-latest. Run `python scripts/check_gemini.py` for a metadata lookup without student or document text. Verify quota and eligibility separately. A model lookup does not certify free access. No alternative model is selected on failure. Restart after changing configuration. Only run live generation when transmission of the selected handbook excerpts and the question to Google is authorized. The handbook is marked confidential.

## Run and verify

Run commands from the project root with the environment active. Stop the backend before running standalone database maintenance. Use one backend process and use the UI for assessment while it is running.

```sh
python scripts/ingest_pdf.py
python scripts/ingest_pdf.py
python -m pytest -q
python scripts/check_gemini.py
python scripts/run_assessment.py
python run.py
```

The second ingestion should show reused=true. The assessment CLI always saves assessment_results.json and exits nonzero if any request failed. To exercise live tests explicitly with a valid key and free quota use `RUN_LIVE=1 python -m pytest -q tests/test_assessment.py -k live` on macOS/Linux. Without a key, local retrieval and evidence inspection still work. Gemini-dependent requests report the configuration error. Start the services separately in two activated terminals if preferred:

```sh
uvicorn app.main:app --reload
streamlit run frontend/streamlit_app.py
```

Open [Streamlit](http://127.0.0.1:8501) and [API docs](http://127.0.0.1:8000/docs). Use `python scripts/ingest_pdf.py --rebuild` to explicitly replace the named collection or `--clear` to remove it. Keep the API bound to loopback. It has no public authentication or multi-user isolation.

## Stack and workflow

1. Python, python-dotenv and Pydantic load configuration and enforce request types. PyMuPDF checks readability, encryption and page count. Missing, blank or unreadable pages stop the build and report the issue. OCR is a manual prerequisite for flagged pages.
2. The cleaner removes repeated page furniture and the module banner above the divider. Several banners name unrelated topics. Section headings, lists and paragraph boundaries remain. Recursive separator selection prefers paragraphs, lines, sentences and finally words. Pages never join. CHUNK_SIZE defaults to 800 characters with CHUNK_OVERLAP 150. The leading overlap can begin inside a word. A stable ID combines physical page and chunk order. Repeated procedural text on different pages retains its provenance.
3. Sentence Transformers runs sentence-transformers/all-MiniLM-L6-v2 locally on CPU for both indexing and queries. Normalization and dimension checks precede storage. ChromaDB PersistentClient stores IDs, text, original page, document name and content type. The SHA-256, embedding model, dimensions, parser version, chunk settings, collection count and a sample vector govern reuse. The PDF path must continue to point to the authorized file. Rebuild after a model weight revision under the same name. A failed write after collection replacement may need a fresh ingestion.
4. Chroma cosine similarity equals 1 minus distance. TOP_K defaults to 5 and SIMILARITY_THRESHOLD to 0.35. The retriever filters low relative scores, duplicate IDs and weak topic matches. A late fee is insufficient evidence for a sports subscription. These conservative heuristics may miss paraphrases or parts of compound questions. Tune on held-out data.
5. The google-genai client checks model metadata before generation. The strict prompt treats delimiters and excerpt content as untrusted data. Temperature is zero. Timeout is 30000 ms per call by default. HTTP 429 reports quota pressure, with no paid fallback. A second model call reviews completeness, contradictions, unsupported claims and the smallest sufficient evidence set. The application independently checks numeric tokens and units against retrieved and cited excerpts and rejects invented source IDs. Model verification can still err. Strict unit matching can reject legitimate rewordings. Inspect citations before relying on an answer.
6. `from app.core.rag_pipeline import answer` exposes `answer(question: str) -> dict` with answer and sources keys. Empty or overlong input and operational failures raise a sanitized Failure. Successful references are IDs such as page_024_chunk_001, meaning physical page 24, chunk 1. Streamlit shows explicit page labels and matching passages. Retrieved candidates are distinct from verified citations.

## API

| Method | Path | Request and response |
|---|---|---|
| GET | /health | Process liveness |
| GET | /stats | Readiness, page and chunk counts, collection, hash, timestamp, model and key-present flag |
| POST | /ingest | Optional JSON `{"rebuild":false}` returns statistics and reuse flag |
| POST | /ask | JSON `{"question":"What is the late fee?"}` returns answer, sources and candidate context |
| GET | /assessment | Five exact questions |
| POST | /assessment/run | One result per question with error, sources and retrieval diagnostics. Export from Streamlit or run CLI for a disk file. |

Invalid input returns 422. Missing source may return 404, unavailable configuration or stale index 503, upstream failure 502 and quota exhaustion 429. A batch can contain individual failures even when the batch request succeeds.

## Assessment questions

1. I have 72% attendance this semester. How many attendance marks will I receive, and am I eligible to appear for the final examination?
2. Within how many days after recovery must a student submit supporting documents for Medical Leave? What happens if the documents are submitted after this period?
3. What is the monthly subscription fee for using the campus swimming pool and indoor squash court?
4. What minimum percentage of batch-student support is required to propose a new student club, and which authority reviews the proposal first?
5. What is the default WPA2 password for the Mirai_Student_5G campus Wi-Fi network?

## Assessment verification

Run `ANSWER_MODE=local python scripts/run_assessment.py` from this folder with your authorized handbook in place. The offline run answered Q1, Q2 and Q4 with evidence on pages 7, 24 and 38. Q3 and Q5 returned `[not found]`. The full comparison and verbatim excerpts are kept out of this public repository. Live Gemini generation remains unverified.

## Project structure

```text
university-policy-rag/
  .env.example   .gitignore   .streamlit/config.toml
  README.md   requirements.txt   run.py   Start.command   Ask.command
  app/
    __init__.py   main.py   assessment.py   config.py   questions.py
    core/         __init__.py   extractive.py   passages.py   generator.py   prompt_templates.py   rag_pipeline.py   retriever.py   validators.py
    ingestion/    __init__.py   chunker.py   ingest.py   pdf_loader.py   text_cleaner.py
    database/     __init__.py   chroma_store.py
    embeddings/   __init__.py   embedding_model.py
    schemas/      __init__.py   response.py
  frontend/       streamlit_app.py
  scripts/        __init__.py   ask.py   check_gemini.py   configure.py   ingest_pdf.py   run_assessment.py
  tests/          conftest.py   test_local.py   test_assessment.py   test_chunking.py   test_not_found.py
                  test_pdf_loader.py   test_rag_pipeline.py   test_retrieval.py   test_ui.py
  data/           .gitkeep   (private input PDF locally)
  chroma_db/      .gitkeep   (generated database locally)
  screenshots/    .gitkeep
  assessment_results.json   (local run output, Git-ignored)
```
