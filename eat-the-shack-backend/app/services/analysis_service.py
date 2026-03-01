import json
from typing import Any, Optional
from uuid import UUID
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException

from app.core.config import settings
from app.models.wrong_question_analysis_history import WrongQuestionAnalysisHistory
from app.schemas.analysis import ProblematicNodesResponse, ScopeNodesResponse, QuizResponse, QuizRequest, QuizQuestion


class AnalysisService:
    @staticmethod
    async def fetch_latest_wrong_analysis(
        db: AsyncSession, *, user_id: int, course_id: UUID
    ) -> Optional[WrongQuestionAnalysisHistory]:
        stmt = (
            select(WrongQuestionAnalysisHistory)
            .where(
                WrongQuestionAnalysisHistory.user_id == user_id,
                WrongQuestionAnalysisHistory.course_id == course_id,
            )
            .order_by(desc(WrongQuestionAnalysisHistory.created_at))
            .limit(1)
        )
        result = await db.execute(stmt)
        return result.scalars().first()

    @staticmethod
    def map_problematic_nodes(analysis_json: dict | None) -> ProblematicNodesResponse:
        payload = analysis_json or {}
        return ProblematicNodesResponse(
            recent_node=payload.get("recent_node"),
            connected_wrong_nodes=payload.get("connected_wrong_nodes", []) or [],
            connection_paths=payload.get("connection_paths", []) or [],
            suggested_review_path=payload.get("suggested_review_path", []) or [],
            cluster_stats=payload.get("cluster_stats", {}) or {},
        )

    @staticmethod
    def map_scope_nodes(course_id: UUID, analysis_json: dict | None) -> ScopeNodesResponse:
        payload = analysis_json or {}
        nodes = payload.get("scope_nodes") or payload.get("syllabus_nodes") or []
        return ScopeNodesResponse(course_id=course_id, scope_nodes=list(nodes))

    @staticmethod
    def build_quiz_via_featherless(
        course_id: UUID,
        request: QuizRequest,
        *,
        incorrect_nodes: list[str] | None = None,
    ) -> QuizResponse:
        """Call Featherless via OpenAI client; surface errors when misconfigured or empty."""
        api_key = settings.FEATHERLESS_API_KEY
        base_url = settings.FEATHERLESS_BASE_URL or "https://api.featherless.ai/v1"
        model = settings.FEATHERLESS_MODEL
        if not api_key:
            raise HTTPException(status_code=503, detail="FEATHERLESS_API_KEY not configured")
        if not model:
            raise HTTPException(status_code=503, detail="FEATHERLESS_MODEL not configured")

        try:
            from openai import OpenAI
        except Exception as exc:  # pragma: no cover
            raise HTTPException(status_code=503, detail=f"OpenAI client unavailable: {exc}")

        try:
            client = OpenAI(api_key=api_key, base_url=base_url)
            prompt = AnalysisService._build_quiz_prompt(request, incorrect_nodes=incorrect_nodes)
            completion = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": "You are a quiz generator that returns JSON."},
                    {"role": "user", "content": prompt},
                ],
                response_format={"type": "json_object"},
            )
            content = completion.choices[0].message.content if completion.choices else None
            if not content:
                raise HTTPException(status_code=502, detail="Featherless returned empty content")
            questions = AnalysisService._parse_quiz_response(content)
            if not questions:
                raise HTTPException(status_code=502, detail="Featherless returned no questions")
            return QuizResponse(course_id=course_id, questions=questions)
        except HTTPException:
            raise
        except Exception as exc:
            raise HTTPException(status_code=502, detail=f"Featherless generation failed: {exc}")

    @staticmethod
    def _build_quiz_prompt(
        request: QuizRequest,
        *,
        incorrect_nodes: list[str] | None = None,
    ) -> str:
        difficulty = request.difficulty or "mixed"
        num = request.num_questions

        # 1. Incorrect nodes from database
        if incorrect_nodes:
            nodes_str = ", ".join(incorrect_nodes)
            focus = (
                f"The student previously answered incorrectly on the following topics/nodes: {nodes_str}. "
                f"Focus the quiz on these weak areas."
            )
        else:
            focus = "The student has no recorded weak areas. Generate general review questions."

        # 2. Placeholder: additional context from frontend
        extra = ""
        if request.additional_context:
            extra = f"\n\nAdditional context provided: {json.dumps(request.additional_context)}"

        return (
            f"{focus}\n\n"
            f"Generate exactly {num} {difficulty} difficulty quiz questions.\n"
            f"Return a JSON object with a \"questions\" key containing a list. "
            f"Each item must have: \"question\" (string), \"options\" (list of 4 strings), "
            f"\"answer\" (the correct option string), \"explanation\" (string).{extra}"
        )

    @staticmethod
    def _parse_quiz_response(raw: Any) -> list[QuizQuestion]:
        """Normalize Featherless/OpenAI response into QuizQuestion list; never returns empty."""
        if raw is None:
            return []

        if isinstance(raw, dict):
            candidate = raw.get("questions")
            parsed = AnalysisService._coerce_questions(candidate)
            if parsed:
                return parsed

        if isinstance(raw, str):
            try:
                data = json.loads(raw)
                if isinstance(data, dict):
                    parsed = AnalysisService._coerce_questions(data.get("questions"))
                    if parsed:
                        return parsed
                if isinstance(data, list):
                    parsed = AnalysisService._coerce_questions(data)
                    if parsed:
                        return parsed
            except Exception:
                return [QuizQuestion(question=raw)]

        text_val = getattr(raw, "text", None)
        if isinstance(text_val, str):
            try:
                data = json.loads(text_val)
                parsed = AnalysisService._coerce_questions(data.get("questions") if isinstance(data, dict) else data)
                if parsed:
                    return parsed
            except Exception:
                return [QuizQuestion(question=text_val)]

        # Last resort: stringify the whole response
        return [QuizQuestion(question=str(raw))]

    @staticmethod
    def _coerce_questions(candidate: Any) -> list[QuizQuestion]:
        questions: list[QuizQuestion] = []
        if isinstance(candidate, list):
            for item in candidate:
                if isinstance(item, dict):
                    questions.append(
                        QuizQuestion(
                            question=str(item.get("question") or item.get("q") or ""),
                            options=item.get("options"),
                            answer=item.get("answer"),
                            explanation=item.get("explanation"),
                        )
                    )
                else:
                    questions.append(QuizQuestion(question=str(item)))
        return [q for q in questions if q.question]
