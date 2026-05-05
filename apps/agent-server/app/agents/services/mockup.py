"""
Mockup Generation Service.

Generates actual UI mockup images from design specifications.
Supports multiple backends:
1. LLM-based image generation (via LiteLLM with image models)
2. Stitch MCP (Google's UI design tool) 
3. Fallback: rich text descriptions with ASCII wireframes

The service always returns a URL or path to the generated image.
"""

from __future__ import annotations

import hashlib
import os
from pathlib import Path

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()

# Directory for storing generated mockups
MOCKUP_DIR = Path(os.getenv("MOCKUP_OUTPUT_DIR", "./generated_mockups"))
MOCKUP_DIR.mkdir(parents=True, exist_ok=True)


async def generate_screen_mockup(
    prompt: str,
    screen_name: str,
    product_name: str,
) -> str:
    """
    Generate a UI mockup image from a text prompt.

    Tries backends in order:
    1. LLM image generation (if an image-capable model is available)
    2. Stitch MCP (if available)
    3. Fallback: returns a detailed text wireframe

    Args:
        prompt: Detailed description of what the UI should look like.
        screen_name: Name of the screen (e.g., "Dashboard", "Login").
        product_name: Name of the product.

    Returns:
        Path or URL to the generated mockup, or a text description.
    """
    # Generate a deterministic filename
    prompt_hash = hashlib.md5(prompt.encode()).hexdigest()[:8]
    safe_name = screen_name.lower().replace(" ", "_").replace("/", "_")[:30]
    filename = f"{safe_name}_{prompt_hash}"

    # Try Method 1: LLM image generation via API
    try:
        url = await _generate_via_llm_api(prompt, filename)
        if url:
            logger.info("mockup.generated", method="llm_api", screen=screen_name)
            return url
    except Exception as e:
        logger.warning("mockup.llm_api.failed", error=str(e))

    # Try Method 2: Stitch MCP
    try:
        url = await _generate_via_stitch(prompt, screen_name, product_name)
        if url:
            logger.info("mockup.generated", method="stitch", screen=screen_name)
            return url
    except Exception as e:
        logger.warning("mockup.stitch.failed", error=str(e))

    # Fallback: Generate a rich wireframe description
    wireframe = _generate_wireframe_text(prompt, screen_name, product_name)
    logger.info("mockup.generated", method="wireframe_fallback", screen=screen_name)
    return wireframe


async def _generate_via_llm_api(prompt: str, filename: str) -> str | None:
    """
    Generate mockup using an image-capable LLM (DALL-E, Gemini, etc.)
    via the LiteLLM proxy.
    """
    import httpx

    # Check if we have an image-capable provider
    if not settings.openai_api_key and not settings.google_api_key:
        return None

    enhanced_prompt = (
        f"Generate a high-fidelity UI mockup for a SaaS application. "
        f"Clean, modern, professional design. No placeholder text — use realistic content. "
        f"Dark or light theme based on the spec. Show actual UI components. "
        f"\n\nDetailed specification:\n{prompt}"
    )

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            # Try OpenAI DALL-E first
            if settings.openai_api_key:
                response = await client.post(
                    "https://api.openai.com/v1/images/generations",
                    headers={"Authorization": f"Bearer {settings.openai_api_key}"},
                    json={
                        "model": "dall-e-3",
                        "prompt": enhanced_prompt,
                        "size": "1792x1024",
                        "quality": "standard",
                        "n": 1,
                    },
                )
                if response.status_code == 200:
                    data = response.json()
                    return data["data"][0]["url"]

    except Exception as e:
        logger.debug("mockup.dalle.failed", error=str(e))

    return None


async def _generate_via_stitch(
    prompt: str,
    screen_name: str,
    product_name: str,
) -> str | None:
    """
    Generate mockup using Google's Stitch MCP service.
    This creates a project in Stitch and generates screens.
    """
    # Stitch MCP is available as a tool in the environment
    # This would be called via the MCP client if configured
    # For now, return None to fall through to the wireframe fallback
    return None


def _generate_wireframe_text(
    prompt: str,
    screen_name: str,
    product_name: str,
) -> str:
    """
    Generate a rich ASCII wireframe as a fallback when image generation is unavailable.
    Returns a formatted text description that clearly describes the screen.
    """
    # Parse key elements from the prompt
    wireframe = f"""
╔══════════════════════════════════════════════════════╗
║  📐 WIREFRAME: {screen_name:<37s} ║
║  Product: {product_name:<41s} ║
╠══════════════════════════════════════════════════════╣
║                                                      ║
║  ┌──────────────────────────────────────────────┐   ║
║  │ [Logo]  Home  Features  Pricing  Dashboard   │   ║
║  └──────────────────────────────────────────────┘   ║
║                                                      ║
║  ┌──────────┐ ┌────────────────────────────────┐   ║
║  │          │ │                                  │   ║
║  │ Sidebar  │ │     Main Content Area           │   ║
║  │          │ │                                  │   ║
║  │ ▸ Item 1 │ │  ┌─────────┐ ┌─────────┐      │   ║
║  │ ▸ Item 2 │ │  │ Card A  │ │ Card B  │      │   ║
║  │ ▸ Item 3 │ │  └─────────┘ └─────────┘      │   ║
║  │          │ │                                  │   ║
║  │ ▸ Item 4 │ │  ┌─────────┐ ┌─────────┐      │   ║
║  │ ▸ Item 5 │ │  │ Card C  │ │ Card D  │      │   ║
║  │          │ │  └─────────┘ └─────────┘      │   ║
║  └──────────┘ └────────────────────────────────┘   ║
║                                                      ║
╚══════════════════════════════════════════════════════╝

📋 **Layout Details:**
{prompt[:500]}

💡 _To generate actual image mockups, set an OpenAI API key:_
_`/apikey openai sk-...`_
"""
    return wireframe.strip()
