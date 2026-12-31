from app.services.answer_service import AnswerService


def test_build_context():
    service = AnswerService(
        retrieval_service=None,
        gemini_client=None,
    )

    retrieved_chunks = [
        {
            "document_name": "HR_Policy.pdf",
            "page_number": 3,
            "section": "Leave Policy",
            "content": "Employees receive 20 days of annual leave.",
        }
    ]

    context = service.build_context(retrieved_chunks)

    assert "HR_Policy.pdf" in context
    assert "Page: 3" in context
    assert "Leave Policy" in context
    assert "20 days of annual leave" in context


def test_build_prompt():
    service = AnswerService(
        retrieval_service=None,
        gemini_client=None,
    )

    question = "What is the annual leave policy?"
    context = "Employees receive 20 days of annual leave."

    prompt = service.build_prompt(
        question=question,
        context=context,
    )

    assert question in prompt
    assert context in prompt
    assert "ONLY" in prompt
    assert "Do not use your general knowledge" in prompt
    assert "not found in the uploaded documents" in prompt


def test_answer_question_successfully():
    class FakeRetrievalService:
        def retrieve(self, session_id, question, document_ids=None):
            return [
                {
                    "document_id": "doc-123",
                    "document_name": "HR_Policy.pdf",
                    "chunk_index": 2,
                    "page_number": 3,
                    "section": "Leave Policy",
                    "content": "Employees receive 20 days of annual leave.",
                    "score": 0.85,
                }
            ]

    class FakeGeminiClient:
        def generate_response(self, prompt):
            assert "20 days of annual leave" in prompt
            return "Employees receive 20 days of annual leave."

    service = AnswerService(
        retrieval_service=FakeRetrievalService(),
        gemini_client=FakeGeminiClient(),
    )

    result = service.answer_question(
        session_id="session-123",
        question="What is the annual leave policy?",
    )

    assert result["answer"] == (
        "Employees receive 20 days of annual leave."
    )

    assert len(result["sources"]) == 1
    assert result["sources"][0]["document_name"] == "HR_Policy.pdf"
    assert result["sources"][0]["page_number"] == 3


def test_answer_question_handles_empty_retrieval():
    class FakeRetrievalService:
        def retrieve(self, session_id, question, document_ids=None):
            return []

    class FakeGeminiClient:
        def generate_response(self, prompt):
            raise AssertionError(
                "Gemini should not be called when retrieval is empty"
            )

    service = AnswerService(
        retrieval_service=FakeRetrievalService(),
        gemini_client=FakeGeminiClient(),
    )

    result = service.answer_question(
        session_id="session-123",
        question="What is the company's salary policy?",
    )

    assert result["answer"] == (
        "The requested information was not found "
        "in the uploaded documents."
    )

    assert result["sources"] == []


def test_answer_question_preserves_multiple_sources():
    class FakeRetrievalService:
        def retrieve(self, session_id, question, document_ids=None):
            return [
                {
                    "document_id": "doc-101",
                    "document_name": "HR_Policy.pdf",
                    "chunk_index": 1,
                    "page_number": 3,
                    "section": "Leave Policy",
                    "content": "Annual leave is 20 days.",
                },
                {
                    "document_id": "doc-102",
                    "document_name": "Employee_Handbook.pdf",
                    "chunk_index": 2,
                    "page_number": 5,
                    "section": "Employee Benefits",
                    "content": "Employees receive annual leave.",
                },
            ]

    class FakeGeminiClient:
        def generate_response(self, prompt):
            return "Both documents describe annual leave."

    service = AnswerService(
        retrieval_service=FakeRetrievalService(),
        gemini_client=FakeGeminiClient(),
    )

    result = service.answer_question(
        session_id="session-123",
        question="Compare annual leave information.",
    )

    assert len(result["sources"]) == 2
    assert result["sources"][0]["document_name"] == "HR_Policy.pdf"
    assert result["sources"][1]["document_name"] == "Employee_Handbook.pdf"
    assert result["sources"][0]["page_number"] == 3
    assert result["sources"][1]["page_number"] == 5