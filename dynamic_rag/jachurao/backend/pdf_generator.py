import os
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
import google.generativeai as genai

def generate_summary():
    SUMMARY_FILE= r"R:/download/Aku/Aku/dynamic_rag/jachurao/backend/summary.txt"
    if os.path.exists(SUMMARY_FILE):
        os.remove(SUMMARY_FILE)
    # Load environment variables from .env
    load_dotenv("R:/download/Aku/Aku/dynamic_rag/jachurao/backend/.env")
    genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))

    model = ChatGoogleGenerativeAI(model="gemini-2.0-flash") # Using a more stable model

    try:
        with open("R:/download/Aku/Aku/dynamic_rag/cache.txt", "r", encoding="utf-8") as file:
            file_content = file.read()
            print(file_content)
        # Generate a summary
        prompt = f"Summarize the following text in detail:\n\n{file_content}"
        response = model.invoke(prompt) # Using invoke for single-turn interaction
        print("Response:", response) # Print the response for debugging 
        # Save the summary to a file
        with open("summary.txt", "w", encoding="utf-8") as out_file:
            out_file.write(response.content) # Accessing the content attribute
        print("wrote to txt file")
        print("✅ Summary saved to summary.txt")

    except FileNotFoundError:
        print("❌ Error: cache.txt not found. Please ensure the file exists in the same directory." ,FileNotFoundError)
    except Exception as e:
        print(f"❌ An error occurred: {e}")