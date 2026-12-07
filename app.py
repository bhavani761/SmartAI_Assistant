

from flask import Flask, render_template, request, jsonify
import requests
import sqlite3
from ddgs import DDGS
from datetime import datetime

app = Flask(__name__)

# Ollama Configuration
OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL_NAME = "llama3.2:1b"

DATABASE = "chat_history.db"


# ---------------- DATABASE ----------------

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def create_database():

    conn = get_db()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS chat_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_message TEXT NOT NULL,
            ai_reply TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()


create_database()


# ---------------- HOME PAGE ----------------

@app.route("/")
def home():
    return render_template("index.html")


# ---------------- WEB SEARCH ----------------

def web_search(query):

    try:

        with DDGS() as ddgs:

            results = list(
                ddgs.text(query, max_results=5)
            )

        search_text = ""

        for item in results:

            search_text += (
                f"\n{item.get('title', '')}: "
                f"{item.get('body', '')}\n"
            )

        return search_text

    except Exception as e:

        print("Web Search Error:", e)

        return ""


# ---------------- CHAT API ----------------

@app.route("/chat", methods=["POST", "OPTIONS"])
def chat():

    if request.method == "OPTIONS":
        return "", 204

    try:

        data = request.get_json(silent=True) or {}

        user_message = data.get("message", "").strip()

        history = data.get("history", [])

        if not user_message:

            return jsonify({
                "reply": "Please enter a message."
            }), 400

        # Web Search Keywords

        keywords = [
            "latest",
            "today",
            "current",
            "recent",
            "news",
            "2026",
            "weather"
        ]

        search_context = ""

        if any(word in user_message.lower() for word in keywords):

            search_context = web_search(user_message)

        # System Prompt

        system_prompt = """
        You are SmartAI Assistant.

        Give friendly, clear and helpful answers.

        Explain difficult topics in simple English.

        Provide correct programming code.

        Give step-by-step explanations for beginners.

        Use web search information carefully.

        Never refuse normal questions just because
        internet search is unavailable.
        """

        if search_context:

            system_prompt += (
                "\n\nWeb Search Information:\n"
                + search_context
            )

        messages = [
            {
                "role": "system",
                "content": system_prompt
            }
        ]

        # Previous Conversation

        for item in history[-10:]:

            if item.get("role") in ["user", "assistant"]:

                messages.append({
                    "role": item["role"],
                    "content": str(item.get("content", ""))
                })

        # Current Question

        messages.append({
            "role": "user",
            "content": user_message
        })

        # Ollama Connection

        response = requests.post(
            OLLAMA_URL,
            json={
                "model": MODEL_NAME,
                "messages": messages,
                "stream": False
            },
            timeout=120
        )

        response.raise_for_status()

        result = response.json()

        ai_reply = result["message"]["content"]

        # SAVE CHAT TO DATABASE

        conn = get_db()

        conn.execute("""
            INSERT INTO chat_history
            (user_message, ai_reply, created_at)
            VALUES (?, ?, ?)
        """, (
            user_message,
            ai_reply,
            datetime.now().strftime("%d-%m-%Y %H:%M:%S")
        ))

        conn.commit()
        conn.close()

        return jsonify({
            "reply": ai_reply
        })

    except requests.exceptions.ConnectionError:

        return jsonify({
            "reply": "Ollama is not running. Please start Ollama."
        }), 503

    except requests.exceptions.Timeout:

        return jsonify({
            "reply": "The AI is taking too long. Please try again."
        }), 504

    except Exception as e:

        print("Chat Error:", e)

        return jsonify({
            "reply": "Sorry! Something went wrong."
        }), 500


# ---------------- CHAT HISTORY PAGE ----------------

@app.route("/history")
def history():

    conn = get_db()

    chats = conn.execute("""
        SELECT * FROM chat_history
        ORDER BY id DESC
    """).fetchall()

    conn.close()

    return render_template(
        "history.html",
        chats=chats
    )


# ---------------- HISTORY API ----------------

@app.route("/api/history")
def history_api():

    conn = get_db()

    chats = conn.execute("""
        SELECT * FROM chat_history
        ORDER BY id DESC
    """).fetchall()

    conn.close()

    return jsonify([
        dict(chat) for chat in chats
    ])


# ---------------- DELETE HISTORY ----------------

@app.route("/clear-history", methods=["POST"])
def clear_history():

    conn = get_db()

    conn.execute("DELETE FROM chat_history")

    conn.commit()
    conn.close()

    return jsonify({
        "message": "Chat history deleted successfully!"
    })


# ---------------- HEALTH CHECK ----------------

@app.route("/health")
def health():

    return jsonify({
        "status": "success",
        "message": "SmartAI Backend is running",
        "model": MODEL_NAME
    })


# ---------------- RUN APPLICATION ----------------

if __name__ == "__main__":

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )