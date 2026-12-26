"""Streamlit web interface for GroundCheck."""

from pathlib import Path

import streamlit as st

from groundcheck import check_grounding


st.set_page_config(page_title="GroundCheck", page_icon="✅", layout="wide")


def load_default_policy() -> str:
    policy_path = Path(__file__).with_name("policy.txt")
    if policy_path.exists():
        return policy_path.read_text(encoding="utf-8")
    return ""


st.title("GroundCheck")
st.caption("Check whether an AI answer is supported by a reference policy.")

left, right = st.columns(2)
with left:
    reference_text = st.text_area(
        "Reference policy",
        value=load_default_policy(),
        height=360,
        help="The source of truth used to evaluate the answer.",
    )

with right:
    answer_text = st.text_area(
        "AI answer",
        height=360,
        placeholder="Paste the answer you want to check here...",
    )

if st.button("Check grounding", type="primary", use_container_width=True):
    if not reference_text.strip() or not answer_text.strip():
        st.warning("Please provide both a reference policy and an AI answer.")
    else:
        result = check_grounding(reference_text, answer_text)
        verdict = result.overall_verdict

        if verdict == "supported":
            st.success("Overall verdict: SUPPORTED")
        elif verdict == "partially_supported":
            st.warning("Overall verdict: PARTIALLY SUPPORTED")
        else:
            st.error("Overall verdict: UNSUPPORTED")

        if result.flags:
            st.info("Diagnostics: " + ", ".join(result.flags))

        st.subheader("Claim-level results")
        for index, claim in enumerate(result.claims, start=1):
            label = claim.verdict.upper().replace("_", " ")
            with st.expander(f"{index}. {label}: {claim.claim}", expanded=True):
                st.write(claim.reason)
                st.caption(f"Match score: {claim.score:.3f}")
                if claim.evidence:
                    st.markdown("**Closest policy evidence:**")
                    st.write(claim.evidence)

        if result.missing_facts:
            st.subheader("Facts not covered by the answer")
            for fact in result.missing_facts:
                st.markdown(f"- {fact}")
