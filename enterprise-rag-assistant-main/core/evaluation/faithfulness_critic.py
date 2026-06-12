"""Score whether the LLM answer is grounded in retrieved context."""

import json


def grade_faithfulness(answer: str, contexts: list, groq_client) -> dict:
    if not contexts:
        return {
            "score": 100,
            "is_faithful": True,
            "reasoning": "No context provided to check against.",
        }

    combined_context = "\n---\n".join(contexts)
    eval_prompt = f"""
    You are an expert evaluator for Medical Assist AI.
    Determine if the ANSWER is faithful to the CONTEXT (no hallucination).

    CONTEXT:
    {combined_context}

    ANSWER:
    {answer}

    Respond in JSON with keys: score (0-100), is_faithful (bool), reasoning (str).
    Consider unfaithful if score is below 70.
    """

    try:
        response = groq_client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[{"role": "user", "content": eval_prompt}],
            temperature=0,
            response_format={"type": "json_object"},
        )
        return json.loads(response.choices[0].message.content.strip())
    except Exception as e:
        return {
            "score": 0,
            "is_faithful": False,
            "reasoning": f"Evaluation failed: {e}",
        }
