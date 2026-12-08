import asyncio as asy
import json as js
import logging as lg

import fastapi as fa

import services.llm as llm

chat_router = fa.APIRouter(prefix="/chat")

log = lg.getLogger(__name__)


@chat_router.post("/chat")
def chat(request: dict):
    """Chat with llm"""

    async def sse_wrapper():
        try:
            async for event in llm.generate(request):
                yield f"data: {js.dumps(event)}\n\n"
        except asy.CancelledError:
            log.info("Client cancelled the stream")
        except Exception as e:
            log.warning(f"Stream interrupted due to connection failure: {e}")

    return fa.responses.StreamingResponse(sse_wrapper(), media_type="text/event-stream")
