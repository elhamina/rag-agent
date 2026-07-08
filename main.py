from rag_core import (
    sanitize_client_id,
    tenant_exists,
    get_chunk_count,
    add_text_to_knowledge_base,
    ask_question,
)

# --- Identity: which tenant/client is this? ---
client_id_raw = input("Enter your client_id (new or existing): ").strip()
client_id = sanitize_client_id(client_id_raw)

if client_id != client_id_raw:
    print(f"(Using Clien ID: '{client_id}')")

is_new_client = not tenant_exists(client_id)

if is_new_client:
    print(f"\nNew client '{client_id}' detected — no knowledge base yet.")
    add_content = "yes"
else:
    existing_count = get_chunk_count(client_id)
    print(f"\nWelcome back, '{client_id}'. Your knowledge base has {existing_count} chunks stored.")
    add_content = input("Add more content before asking questions? (yes/no): ").strip().lower()

# --- Knowledge Management: let them add content ---
if add_content in ("yes", "y"):
    print("\nPaste content to add to your knowledge base.")
    print("Type 'done' on its own line when finished.\n")

    lines = []
    while True:
        line = input()
        if line.strip().lower() == "done":
            break
        lines.append(line)

    if lines:
        new_text = "\n".join(lines)
        added = add_text_to_knowledge_base(client_id, new_text)
        print(f"Added {added} new chunks to '{client_id}'s knowledge base.")

# --- AI Runtime: scoped Q&A loop ---
print("\nAsk questions about your knowledge base.\n")

while True:
    question = input("Ask a question (or type 'exit' to quit): ").strip()
    if question.lower() == "exit":
        print("Goodbye!")
        break
    if not question:
        continue
    answer = ask_question(client_id, question)
    print("\nAnswer:", answer, "\n")