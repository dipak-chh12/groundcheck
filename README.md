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

The same grounding step could sit between an AI output and a real-world action:

1. Take a policy, SOP, or inspection checklist as the reference.
2. Check the AI-generated reply, tutor answer, or inspection explanation claim by
   claim.
3. Allow supported output to proceed and flag unsupported or contradicted output
   for human review.

That pattern could support WAWM's WhatsApp replies, Academy's tutor answers, and
Assure's inspection decisions. The diagram below shows the flow; this prototype
demonstrates the GroundCheck step without integrating with the actual frty2
products.

![GroundCheck and frty2 grounded AI decisions](frty2-groundcheck.svg?v=2)
