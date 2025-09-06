from fastapi import FastAPI, APIRouter, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List , Literal , Dict
from openai import AzureOpenAI
# from fastapi.responses import StreamingResponse
import asyncio
from time import sleep
import os, json, logging
from dotenv import load_dotenv

load_dotenv()

AZURE_ENDPOINT = os.getenv("ENDPOINT_URL")
API_KEY = os.getenv("AZURE_OPENAI_KEY")
API_VERSION = "2024-05-01-preview"
ASSIST_ID = os.getenv("ASSISTANT_ID")

client = AzureOpenAI(
    azure_endpoint=AZURE_ENDPOINT,
    api_key=API_KEY,
    api_version=API_VERSION
)

app = FastAPI()


# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Adjust in prod
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Azure OpenAI config
client = AzureOpenAI(
    azure_endpoint=os.getenv("ENDPOINT_URL"),
    api_key=os.getenv("AZURE_OPENAI_KEY"),
    api_version="2024-05-01-preview"
)

DEPLOYMENT_NAME = os.getenv("DEPLOYMENT_NAME")

# Shared chat history (single session)
chat_history: List[Dict] = []


class Message(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class ChatRequest(BaseModel):
    message: Message


@app.post("/chat")
async def chat_with_azure(request: ChatRequest):
    try:
        # Add user's message to history
        chat_history.append(request.message.dict())

        # Stream response from Azure OpenAI
        full_response = ""
        stream = client.chat.completions.create(
            model=DEPLOYMENT_NAME,
            messages=chat_history,
            stream=True
        )

        # Collect and add assistant's response to history
        assistant_response = {"role": "assistant", "content": ""}
        for chunk in stream:
            if chunk.choices:
                delta = chunk.choices[0].delta
                if delta and delta.content:
                    assistant_response["content"] += delta.content
                    full_response += delta.content

        chat_history.append(assistant_response)

        return {"response": full_response}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# # Request format
# class Message(BaseModel):
#     role: Literal["user", "assistant"]
#     content: str


# class ChatRequest(BaseModel):
#     messages: List[Message]


# @app.post("/chat")
# async def chat_with_azure(request: ChatRequest):
#     try:
#         full_response = ""
#         stream = client.chat.completions.create(
#             model=DEPLOYMENT_NAME,
#             messages=[m.dict() for m in request.messages],
#             stream=True
#         )

#         for chunk in stream:
#             if chunk.choices:
#                 delta = chunk.choices[0].delta
#                 if delta and delta.content:
#                     full_response += delta.content

#         return {"response": full_response}
#     except Exception as e:
#         raise HTTPException(status_code=500, detail=str(e))




# router = APIRouter()


# # ======== MODELS ========
# class Message(BaseModel): 
#     role: str 
#     content: str 

# class ChatRequest(BaseModel): 
#     thread_id: Optional[str] = None 
#     # assist_id: str 
#     messages: List[Message] 

# class ChatResponse(BaseModel):
#     thread_id: str 
#     message_id: str 
#     role: str 
#     assist_id: Optional[str] 
#     content: Optional[str] 

# class ChatHistoryResponse(BaseModel):
#     content: List[ChatResponse]
#     has_more: bool 
#     oldest_message_id: Optional[str]


# # ======== UTILITIES ========
# def create_message_and_run(assistant, query, thread):
#     client.beta.threads.messages.create(thread_id=thread, role="user", content=query)
#     run = client.beta.threads.runs.create_and_poll(thread_id=thread, assistant_id=assistant)
#     return run

# def run_conversation(run, thread):
#     if run.status == "requires_action":
#         tools_calls = run.required_action.submit_tool_outputs.tool_calls
#         tools_outputs = []
#         for tool_call in tools_calls:
#             # Stub logic; implement function calling as needed
#             tools_outputs.append({
#                 "tool_call_id": tool_call.id,
#                 "output": json.dumps("Tool output")
#             })
#         if tools_outputs:
#             run = client.beta.threads.runs.submit_tool_outputs_and_poll(
#                 thread_id=thread,
#                 run_id=run.id,
#                 tool_outputs=tools_outputs
#             )
#     return run

# def get_chat_response(prompt, thread, assistant):
#     try:
#         if not thread:
#             thread_obj = client.beta.threads.create()
#             thread = thread_obj.id

#         run = create_message_and_run(assistant, prompt, thread)

#         if run.status == "requires_action":
#             run = run_conversation(run, thread)

#         if run.status != "completed":
#             raise ValueError(f"Run did not complete. Status: {run.status}")

#         messages = client.beta.threads.messages.list(thread_id=thread, order="asc")
#         if not messages.data:
#             raise ValueError("No messages retrieved.")

#         assistant_message = messages.data[-1]
#         response_text = assistant_message.content[0].text.value
#         return response_text, assistant_message.id, thread, assistant_message.assistant_id

#     except Exception as e:
#         logging.error(f"Error in get_chat_response: {str(e)}", exc_info=True)
#         raise HTTPException(status_code=500, detail=str(e))

# def retrieve_chat_history(thread_id: str, before_message_id: Optional[str] = None, limit: int = 50):
#     try:
#         params = {"thread_id": thread_id, "limit": limit, "order": "desc"}
#         if before_message_id:
#             params["before"] = before_message_id
#         message_lst = client.beta.threads.messages.list(**params)
#         messages = message_lst.data
#         chat_history = []

#         for msg in messages:
#             content = None
#             if msg.content:
#                 try:
#                     content = msg.content[0].text.value
#                 except (IndexError, AttributeError):
#                     pass

#             chat_history.append(ChatResponse(
#                 thread_id=msg.thread_id,
#                 message_id=msg.id,
#                 role=msg.role,
#                 assist_id=getattr(msg, 'assistant_id', None),
#                 content=content
#             ))

#         oldest_id = messages[-1].id if messages else None
#         return ChatHistoryResponse(
#             content=chat_history,
#             has_more=bool(message_lst.has_next_page),
#             oldest_message_id=oldest_id
#         )

#     except Exception as e:
#         raise HTTPException(status_code=500, detail=str(e))


# # ======== ROUTES ========
# @router.post("/chat", response_model=ChatResponse)
# async def chat(request: ChatRequest):
#     try:
#         if not request.messages or len(request.messages) == 0:
#             raise HTTPException(status_code=400, detail="At least one message is required.")

#         last_message = request.messages[-1]
#         content, msg_id, thread_id, assist_id = get_chat_response(
#             prompt=last_message.content,
#             thread=request.thread_id,
#             assistant=ASSIST_ID
#         )
#         return ChatResponse(
#             thread_id=thread_id,
#             message_id=msg_id,
#             role="assistant",
#             assist_id=assist_id,
#             content=content
#         )
#     except Exception as e:
#         raise HTTPException(status_code=500, detail=str(e))


# @router.get("/chat/history", response_model=ChatHistoryResponse)
# async def chat_history(thread_id: str, before_message_id: Optional[str] = None):
#     return retrieve_chat_history(thread_id, before_message_id)


# @router.post("/chat/stream")
# async def chat_stream(request: ChatRequest):
#     if not request.messages or len(request.messages) == 0:
#         raise HTTPException(status_code=400, detail="At least one message is required.")

#     last_message = request.messages[-1]

#     async def event_generator():
#         try:
#             thread_id = request.thread_id
#             if not thread_id:
#                 thread_obj = client.beta.threads.create()
#                 thread_id = thread_obj.id

#             # Create message and run
#             client.beta.threads.messages.create(
#                 thread_id=thread_id,
#                 role="user",
#                 content=last_message.content
#             )
#             run = client.beta.threads.runs.create(
#                 thread_id=thread_id,
#                 assistant_id=request.assist_id
#             )

#             # Poll status until completed
#             while True:
#                 run_status = client.beta.threads.runs.retrieve(run.id, thread_id=thread_id)
#                 if run_status.status in ["completed", "failed", "cancelled", "expired"]:
#                     break
#                 yield f"data: Waiting for assistant response...\n\n"
#                 await asyncio.sleep(1)

#             if run_status.status != "completed":
#                 yield f"data: Assistant failed with status {run_status.status}\n\n"
#                 return

#             messages = client.beta.threads.messages.list(thread_id=thread_id, order="asc")
#             if not messages.data:
#                 yield f"data: No messages found.\n\n"
#                 return

#             assistant_message = messages.data[-1]
#             chunks = assistant_message.content[0].text.value.split(" ")
#             for word in chunks:
#                 yield f"data: {word} \n\n"
#                 await asyncio.sleep(0.05)

#             yield f"data: [END]\n\n"

#         except Exception as e:
#             yield f"data: Error: {str(e)}\n\n"

#     return StreamingResponse(event_generator(), media_type="text/event-stream")


# # ======== REGISTER ROUTES ========
# app.include_router(router)
