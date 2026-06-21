import streamlit as st

from src.rag.generate_ans import generate_answer

st.set_page_config(
    page_title="HYBRID_RAG  System",
    layout="wide"
)

st.title("🧠  HYBRID_RAG  System")

query = st.text_input("Ask a question")

if st.button("Search"):

    with st.spinner("Thinking..."):

        result = generate_answer(query)

    st.subheader("Answer")
    st.write(result["answer"])

    
        