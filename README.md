# GroundCheck

GroundCheck is a small deterministic checker for policy-based AI answers. It
compares each claim in an answer with a reference policy and reports whether the
answer is supported, partially supported, or unsupported.

It uses no AI model, paid API, database, or external Python dependency.

## Run it

From this directory:

```bash
python3 groundcheck.py \
  --reference policy.txt \
  --answer examples/mixed_answer.txt \
  --pretty
```

The output is JSON containing:

- `overall_verdict`: `supported`, `partially_supported`, or `unsupported`
- `claims`: the verdict and closest policy evidence for each answer claim
- `missing_facts`: substantive policy sentences not covered by the answer
- `flags`: optional `contradicts_reference` and `off_topic` diagnostics

Try the three core examples:

```bash
python3 groundcheck.py --reference policy.txt --answer examples/supported_answer.txt --pretty
python3 groundcheck.py --reference policy.txt --answer examples/unsupported_answer.txt --pretty
python3 groundcheck.py --reference policy.txt --answer examples/mixed_answer.txt --pretty
```

## Run the tests

```bash
python3 -m unittest -v
```

## Run the web app locally

Install the one web dependency and start the local app:

```bash
python3 -m pip install -r requirements.txt
streamlit run app.py
```

Then open the local URL printed by Streamlit, usually `http://localhost:8501`.

## Deploy a live version

The repository includes `app.py`, a small Streamlit interface around the same
checker. To publish it:

1. Push this repository to GitHub.
2. Sign in at [Streamlit Community Cloud](https://share.streamlit.io/) with GitHub.
3. Choose **New app**, select this repository and branch, and set the main file
   to `app.py`.
4. Click **Deploy**.

Streamlit Community Cloud builds the app from the GitHub repository and gives it
a shareable `streamlit.app` URL. Future commits to the selected branch update
the deployed app.

## Approach and limitations

The checker splits text into sentences, normalizes words, measures key-word
overlap, and checks for obvious contradictions involving negation, numbers, and
opposite terms such as `used`/`unused`. This makes the result predictable and
easy to inspect, but it will not understand every paraphrase or complex
implication. A production version could combine these rules with a natural
language-entailment model or an LLM judge, ideally retaining the evidence shown
by this prototype.

## Possible frty2 connection

The editable [`frty2-groundcheck.excalidraw`](frty2-groundcheck.excalidraw) sketch
shows how this grounding step could support the three frty2 products:

- **WAWM:** check a proposed WhatsApp reply against a business policy or FAQ.
- **Academy:** check a tutor answer against a lesson or staff SOP.
- **Assure:** check an inspection pass/fail explanation against a video transcript
  and inspection checklist.

In production, unsupported or contradictory claims could be blocked or sent for
human review. This prototype demonstrates that core check without integrating
with the actual frty2 products.
