import os
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
import google.generativeai as genai
from dynamic_rag.jachurao.backend.pdf_generator import generate_summary
# Load environment variables from .env
load_dotenv(dotenv_path="R:/download/Aku/Aku/dynamic_rag/jachurao/backend/.env")
genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))

import os

# changes
INITIAL_FILE = r"R:/download/Aku/Aku/dynamic_rag/jachurao/backend/initial.txt"
FD_FILE = r"R:/download/Aku/Aku/dynamic_rag/fd_summary.txt"
LOAN_FILE = r"R:/download/Aku/Aku/dynamic_rag/loan_summary.txt"
CACHE_FILE = "R:/download/Aku/Aku/dynamic_rag/cache.txt" 



# # Remove existing cache.txt if present
# if os.path.exists(CACHE_FILE):
#     os.remove(CACHE_FILE)

# combined_context = ""

# # Add fd_summary.txt
# if os.path.exists(FD_FILE):
#     with open(FD_FILE, "r", encoding="utf-8") as f_fd:
#         fd_context = f_fd.read()
#     combined_context += "----- FD Summary -----\n" + fd_context + "\n\n"
#     print("✅ Added fd_summary.txt to cache.")
# else:
#     print("⚠️ fd_summary.txt not found.")

# # Add loan_summary.txt
# if os.path.exists(LOAN_FILE):
#     with open(LOAN_FILE, "r", encoding="utf-8") as f_loan:
#         loan_context = f_loan.read()
#     combined_context += "----- Loan Summary -----\n" + loan_context + "\n\n"
#     print("✅ Added loan_summary.txt to cache.")
# else:
#     print("⚠️ loan_summary.txt not found.")

# # Add initial.txt
# if os.path.exists(INITIAL_FILE):
#     with open(INITIAL_FILE, "r", encoding="utf-8") as f_initial:
#         initial_context = f_initial.read()
#     combined_context += "----- Initial Context -----\n" + initial_context
#     print("✅ Added initial.txt to cache.")
# else:
#     print("⚠️ initial.txt not found.")

# # Write combined content to cache.txt if there's anything to write
# if combined_context.strip():
#     with open(CACHE_FILE, "w", encoding="utf-8") as f_out:
#         f_out.write(combined_context)
#     print("✅ cache.txt created successfully.")
# else:
#     print("❌ No content found to write. cache.txt not created.")



# # Initialize Gemini model
# model = ChatGoogleGenerativeAI(model="gemini-2.0-flash")

# print("🤖 Gemini Chatbot Initialized! Type 'exit' to quit.")

# # Read cache into memory initially
# with open(CACHE_FILE, "r", encoding="utf-8") as f:
#     cached_context = f.read()


# while True:
#     user_input = input("You: ")
#     if user_input.lower() == "exit": # Exit command exit the chatbot
#         print("Goodbye!")
#         if os.path.exists(CACHE_FILE):
#             os.remove(CACHE_FILE)
#             print("🧹 cache.txt deleted.")
#         break

#     # Build full prompt
#     full_prompt = cached_context + f"\nUser: {user_input}\nGemini:"

#     # Get response from Gemini
#     response = model.invoke(full_prompt)
#     reply = response.content.strip().split('\n')[:3]
#     final_reply = '\n'.join(reply)

#     # Display response
#     print("Gemini:", final_reply)

#     # Update cached context
#     cached_context += f"\nUser: {user_input}\nGemini: {final_reply}"
#     print("Updated cached context.")
#     # Write to cache.txt
#     with open(CACHE_FILE, "a", encoding="utf-8") as file:
#         file.write(f"\nUser: {user_input}\nGemini: {final_reply}")


def store_context_to_cache(context):
    print("Storing context to cache...")
    with open(CACHE_FILE, "w", encoding="utf-8") as file:
        for pair in context["convo"]:
            print("one done")
            file.write(f"User: {pair["User"]}\n")
            file.write(f"Gemini: {pair["Gemini"]}\n")
    
    generate_summary()
    with open(CACHE_FILE, "w", encoding="utf-8") as file:
        file.write("")
        print("Goodbye!")
    # if os.path.exists(CACHE_FILE):
    #     # os.remove(CACHE_FILE)
        
    #     print("🧹 cache.txt deleted.")


def exit_chatbot():
    print("Goodbye!")
    if os.path.exists(CACHE_FILE):
        os.remove(CACHE_FILE)
        print("🧹 cache.txt deleted.")