import pandas as pd
from utils.perplexity_client import ask

def get_top_10_learnings(book_name, api_key):
    result = ask(
        f"Summarize the top 10 learnings from the book '{book_name}'.",
        api_key,
        system="Summarize the top 10 learnings from the book provided.",
    )
    return result if "error" in result else result["content"]

def ask_finance_question(question, api_key):
    result = ask(
        question,
        api_key,
        system="Answer the question as a finance expert. Include relevant citations and sources for the information provided. Don't answer other than finace topics. Just say it's not related to finace ",
    )
    if "error" in result:
        return result

    markdown_response = f"\n\n{result['content']}\n\n"
    if result["citations"]:
        markdown_response += "\n### Sources\n"
        for citation in result["citations"]:
            markdown_response += f"- {citation}\n"
    return markdown_response

def load_books(file_path):
    try:
        books_df = pd.read_csv(file_path, encoding='utf-8')
        return books_df
    except Exception as e:
        return {"error": f"Failed to load books: {str(e)}"}
