
function createVoiceAssistant(config) {

    const button = document.getElementById(config.buttonId);
    const status = document.getElementById(config.statusId);
    const input = document.getElementById("commandInput");
    const form = document.getElementById("commandForm");
    const details = input.closest("details");

    let timer;
    let busy = false;
    let speaking = false;
    let speechVersion = 0;

    // Microphone heading

    const heading = document.createElement("h3");

    heading.className = "voice-heading";
    heading.textContent = "Speak with Wispr Flow";

    button.insertAdjacentElement("afterend", heading);

    input.placeholder = "Speak using Wispr Flow or type here...";
    input.rows = 2;

    // Prepare Wispr Flow

    function prepareVoice() {

        if (details) {
            details.open = true;
        }

        input.focus();

        status.textContent = "Press Caps Lock to speak.";
    }

    button.addEventListener("click", prepareVoice);

    // Process a command

    async function processCommand() {

        clearTimeout(timer);

        const text = input.value.trim();

        if (!text || busy || speaking) {
            return;
        }

        busy = true;

        input.value = "";

        status.textContent = "Processing your command...";

        try {

            await config.onCommand(text);

        } catch (error) {

            console.error(error);

            speak("Something went wrong. Please try again.");

        } finally {

            busy = false;

            if (!speaking) {
                prepareVoice();
            }

            if (input.value.trim()) {
                queueSubmission();
            }
        }
    }

    // Automatically submit completed dictation

    function queueSubmission() {

        clearTimeout(timer);

        if (!input.value.trim() || busy || speaking) {
            return;
        }

        timer = setTimeout(processCommand, 2200);
    }

    input.addEventListener("input", queueSubmission);

    // Manual text submission

    form.addEventListener("submit", function (event) {

        event.preventDefault();
        event.stopImmediatePropagation();

        processCommand();

    }, true);

    // Submit using Enter

    input.addEventListener("keydown", function (event) {

        if (event.key === "Enter" && !event.shiftKey) {

            event.preventDefault();

            processCommand();
        }
    });

    // Speak assistant responses

    function speak(text) {

        if (!("speechSynthesis" in window)) {

            prepareVoice();

            return;
        }

        clearTimeout(timer);

        const version = ++speechVersion;

        window.speechSynthesis.cancel();

        const utterance = new SpeechSynthesisUtterance(text);

        utterance.lang = "en-IN";
        utterance.rate = 0.95;

        const voices = window.speechSynthesis.getVoices();

        const voice =
            voices.find(v => v.lang === "en-IN") ||
            voices.find(v => v.lang === "en-US");

        if (voice) {
            utterance.voice = voice;
            utterance.lang = voice.lang;
        }

        speaking = true;

        status.textContent = "FixFlow is speaking...";

        function finish() {

            if (version !== speechVersion) {
                return;
            }

            speaking = false;

            prepareVoice();

            queueSubmission();
        }

        utterance.onend = finish;
        utterance.onerror = finish;

        window.speechSynthesis.speak(utterance);
    }

    // Stop speech when leaving the page

    window.addEventListener("pagehide", function () {

        clearTimeout(timer);

        speechVersion++;

        if ("speechSynthesis" in window) {
            window.speechSynthesis.cancel();
        }
    });

    // Automatically activate voice input on page load

    prepareVoice();

    return {

        speak: speak,

        start: prepareVoice,

        stop: function () {

            clearTimeout(timer);

            speechVersion++;

            if ("speechSynthesis" in window) {
                window.speechSynthesis.cancel();
            }

            speaking = false;
        }
    };
}
