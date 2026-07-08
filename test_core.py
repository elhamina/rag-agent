from rag_core import add_text_to_knowledge_base, ask_question

add_text_to_knowledge_base("test_client", "Our company Foo Inc sells blue widgets for $10 each.")
print(ask_question("test_client", "What does Foo Inc sell?"))