import requests
import streamlit as st


st.set_page_config(page_title="SQL RAG Assistant", layout="wide")
st.title("SQL RAG Assistant")

api_base_url = st.sidebar.text_input("FastAPI URL", value="http://localhost:8000").rstrip("/")

query_tab, refresh_tab = st.tabs(["Answer Query", "Refresh Ingestion"])

with query_tab:
    st.subheader("Answer Query")
    user_query = st.text_area("Enter your question", height=120)

    if st.button("Get Answer", type="primary"):
        if not user_query.strip():
            st.warning("Please enter a query.")
        else:
            with st.spinner("Retrieving answer..."):
                response = requests.post(
                    f"{api_base_url}/ask",
                    json={"query": user_query.strip()},
                    timeout=600,
                )

            if response.status_code != 200:
                st.error(f"API error: {response.text}")
            else:
                payload = response.json().get("data", {})

                st.success("Answer generated")
                st.markdown("### Answer")
                st.write(payload.get("answer", ""))

                st.markdown("### Top Results")
                for idx, result in enumerate(payload.get("results", []), start=1):
                    with st.expander(f"Result {idx} | Score: {result['score']:.4f}"):
                        st.write(result["metadata"])
                        st.code(result["text"], language="sql")

with refresh_tab:
    st.subheader("Refresh Ingestion")
    st.write("Re-runs full ingestion, rebuilds embeddings/index, and stores new embedding artifacts.")

    if st.button("Refresh and Store Embeddings"):
        with st.spinner("Refreshing ingestion and storing embeddings..."):
            response = requests.post(f"{api_base_url}/refresh", timeout=1800)

        if response.status_code != 200:
            st.error(f"API error: {response.text}")
        else:
            st.success("Refresh completed")
            st.json(response.json().get("data", {}))
