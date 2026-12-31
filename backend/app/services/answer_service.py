from app.domain.chat import ChatMessage


class AnswerService:
    def __init__(
        self,
        retrieval_service,
        gemini_client,
    ):
        self.retrieval_service = retrieval_service
        self.gemini_client = gemini_client

    def build_context(self, retrieved_chunks: list[dict]) -> str:
        context_parts = []

        for chunk in retrieved_chunks:
            document_name = chunk.get("document_name", "Unknown document")
            page_number = chunk.get("page_number")
            section = chunk.get("section")
            content = chunk.get("content", "")

            source = f"Document: {document_name}"

            if page_number is not None:
                source += f"\nPage: {page_number}"

            if section:
                source += f"\nSection: {section}"

            context_parts.append(
                f"{source}\nContent: {content}"
            )

        return "\n\n".join(context_parts)

    def build_history(self, history: list[ChatMessage]) -> str:
        history_parts = []

        for message in history:
            history_parts.append(
                f"{message.role.capitalize()}: {message.content}"
            )

        return "\n".join(history_parts)

    def build_prompt(
        self,
        question: str,
        context: str,
        conversation_history: str = "",
    ) -> str:
        return f"""
You are an Enterprise Document Intelligence Assistant.

Answer the user's question using ONLY the information
available in the document context.

Instructions:
1. Use only document context for factual answers.
2. Use conversation history to understand follow-up questions
   and references such as "it", "they", or "the first one".
3. Do not use your general knowledge to fill missing information.
4. If the answer is unavailable, clearly say:
   "The requested information was not found in the uploaded documents."
5. Do not invent facts, document names, page numbers, or sections.
6. Provide a clear and concise answer.
7. Mention relevant document and section when possible.

Previous Conversation:
{conversation_history}

Document Context:
{context}

Current User Question:
{question}

Answer:
"""

    def answer_question(
        self,
        session_id: str,
        question: str,
        document_ids: list[str] | None = None,
        history: list[ChatMessage] | None = None,
    ) -> dict:

        if history is None:
            history = []

        # Step 1: Retrieve relevant document chunks
        retrieved_chunks = self.retrieval_service.retrieve(
            session_id=session_id,
            question=question,
            document_ids=document_ids,
        )

        # Step 2: Build document and conversation context
        context = self.build_context(retrieved_chunks)
        conversation_history = self.build_history(history)

        # Step 3: Build Gemini prompt
        prompt = self.build_prompt(
            question=question,
            context=context,
            conversation_history=conversation_history,
        )

        # Step 4: Generate answer
        if not retrieved_chunks:
            answer = (
                "The requested information was not found "
                "in the uploaded documents."
            )
        else:
            answer = self.gemini_client.generate_response(prompt)

        # Step 5: Save conversation messages
        history.append(
            ChatMessage(role="user", content=question)
        )
        history.append(
            ChatMessage(role="assistant", content=answer)
        )

        # Step 6: Build source metadata
        sources = [
            {
                "document_id": chunk.get("document_id"),
                "document_name": chunk.get("document_name"),
                "page_number": chunk.get("page_number"),
                "section": chunk.get("section"),
                "chunk_index": chunk.get("chunk_index"),
            }
            for chunk in retrieved_chunks
        ]

        return {
            "answer": answer,
            "sources": sources,
        }
