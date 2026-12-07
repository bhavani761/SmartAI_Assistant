const chatBox = document.getElementById("chatBox");
const chatForm = document.getElementById("chatForm");
const messageInput = document.getElementById("message");
const sendButton = document.getElementById("sendButton");
const statusBox = document.getElementById("status");
const newChatButton = document.getElementById("newChat");

const welcomeHTML = chatBox.innerHTML;

// Display a message in the chat window.
function addMessage(role, text) {
    const message = document.createElement("div");
    message.className = `message ${role}`;

    const label = document.createElement("div");
    label.className = "message-label";
    label.textContent = role === "user" ? "YOU" : "SMARTAI";

    const content = document.createElement("div");
    content.className = "message-content";

    // Safely display text without interpreting it as HTML.
    content.textContent = text;

    message.appendChild(label);
    message.appendChild(content);
    chatBox.appendChild(message);

    chatBox.scrollTop = chatBox.scrollHeight;
}

// Send the user's question to Flask.
chatForm.addEventListener("submit", async function (event) {
    event.preventDefault();

    const question = messageInput.value.trim();

    if (!question || sendButton.disabled) {
        return;
    }

    const welcome = chatBox.querySelector(".welcome");

    if (welcome) {
        welcome.remove();
    }

    addMessage("user", question);

    messageInput.value = "";
    sendButton.disabled = true;
    statusBox.textContent = "SmartAI is thinking...";

    try {
        const response = await fetch("/chat", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                message: question
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Unable to get an answer.");
        }

        addMessage("assistant", data.reply);

    } catch (error) {
        addMessage(
            "assistant",
            "Sorry bro! " + error.message
        );
    } finally {
        sendButton.disabled = false;
        statusBox.textContent = "";
        messageInput.focus();
    }
});

// Start a new conversation.
newChatButton.addEventListener("click", async function () {
    try {
        const response = await fetch("/new-chat", {
            method: "POST"
        });

        if (!response.ok) {
            throw new Error("Could not start a new chat.");
        }

        chatBox.innerHTML = welcomeHTML;
        statusBox.textContent = "";
        messageInput.value = "";

    } catch (error) {
        statusBox.textContent = error.message;
    }
});

// Fill the input when a suggestion is clicked.
document.querySelectorAll(".suggestion").forEach(function (button) {
    button.addEventListener("click", function () {
        messageInput.value = button.textContent.trim();
        messageInput.focus();
    });
});