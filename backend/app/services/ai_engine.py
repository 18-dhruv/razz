import google.generativeai as genai
from app.config import Settings

SYSTEM_PROMPT = """You are a senior business analyst. Given raw sales data summaries,
produce a professional executive brief suitable for C-level leadership.

Structure your response as:
1. **Executive Summary** (2-3 sentences)
2. **Key Metrics** (bullet points of critical numbers)
3. **Regional Performance** (if regional data exists)
4. **Product Insights** (if product data exists)
5. **Trends & Recommendations** (actionable insights)

Keep the tone professional, concise, and data-driven. Use specific numbers."""


async def generate_summary(data_summary: str, settings: Settings) -> str:
    """Generate an AI-powered executive summary from parsed sales data."""
    genai.configure(api_key=settings.gemini_api_key)
    model = genai.GenerativeModel("gemini-1.5-flash")

    prompt = f"{SYSTEM_PROMPT}\n\nHere is the sales data to analyze:\n\n{data_summary}"

    response = await model.generate_content_async(prompt)
    return response.text
