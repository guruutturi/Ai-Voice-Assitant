const micButton = document.getElementById("micButton");
const spokenText = document.getElementById("spokenText");
const botReply = document.getElementById("botReply");

const recognition = new webkitSpeechRecognition() || new SpeechRecognition();
recognition.continuous = false;
recognition.lang = "en-US";

micButton.onclick = () => {
  recognition.start();
  spokenText.textContent = "Listening...";
};

recognition.onresult = (event) => {
  const transcript = event.results[0][0].transcript;
  spokenText.textContent = "You said: " + transcript;
  askBot(transcript);
};

function askBot(question) {
  fetch("/ask", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question }),
  })
    .then((res) => res.json())
    .then((data) => {
      botReply.textContent = "Bot says: " + data.answer;
      speak(data.answer);
    });
}

function askText() {
  const input = document.getElementById("searchInput").value.trim();
  if (input) askBot(input);
}

function speak(text) {
  const synth = window.speechSynthesis;
  const utter = new SpeechSynthesisUtterance(text);
  synth.speak(utter);
}
