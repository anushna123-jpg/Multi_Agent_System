from agents.llm import call_llm

reply = call_llm(
    system="You are a friendly assistant. Answer in one short sentence.",
    prompt="Say hello and tell me you are ready to help build software.",
)

print("Gemini says:")
print(reply)