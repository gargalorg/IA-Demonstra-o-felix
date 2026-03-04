import tkinter as tk
import keyboard
import pyaudio
import threading
from openai import OpenAI
import wave
import io
import json

CHUNK = 1024
FORMAT = pyaudio.paInt16
CHANNELS = 1
RATE = 16000

APP_TITLE = "garg (single-file)"

# Requer OPENAI_API_KEY no ambiente:
# export OPENAI_API_KEY="..."
client = OpenAI()


class ChatbotApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(APP_TITLE)
        self.root.configure(bg="white")


        self.always_on_top_var = tk.BooleanVar(value=True)
        self.hear_response_var = tk.BooleanVar(value=False)
        self.voice_var = tk.StringVar(value="alloy")

        top_frame = tk.Frame(root, bg="white")
        top_frame.pack(fill="x", padx=12, pady=(12, 6))

        title = tk.Label(
            top_frame,
            text="Assistente (single-file)",
            bg="white",
            fg="black",
            font=("Arial", 14, "bold"),
        )
        title.pack(anchor="w")

        opts_frame = tk.Frame(root, bg="white")
        opts_frame.pack(fill="x", padx=12, pady=6)

        self.always_on_top_checkbox = tk.Checkbutton(
            opts_frame,
            text="Always on Top",
            variable=self.always_on_top_var,
            command=self.toggle_always_on_top,
            bg="white",
        )
        self.always_on_top_checkbox.grid(row=0, column=0, sticky="w", padx=(0, 12))

        self.hear_response_checkbox = tk.Checkbutton(
            opts_frame,
            text="Hear the response (TTS)",
            variable=self.hear_response_var,
            bg="white",
        )
        self.hear_response_checkbox.grid(row=0, column=1, sticky="w", padx=(0, 12))

        voice_label = tk.Label(opts_frame, text="Voice:", bg="white")
        voice_label.grid(row=0, column=2, sticky="e")

        self.voice_dropdown = tk.OptionMenu(
            opts_frame,
            self.voice_var,
            "alloy", "echo", "fable", "onyx", "nova", "shimmer"
        )
        self.voice_dropdown.grid(row=0, column=3, sticky="w", padx=(6, 0))

        self.root.attributes("-topmost", self.always_on_top_var.get())

        chat_frame = tk.Frame(root, bg="white")
        chat_frame.pack(fill="both", expand=True, padx=12, pady=6)

        self.chat_display = tk.Text(
            chat_frame,
            height=16,
            state="disabled",
            wrap="word",
            bg="lightgrey",
        )
        self.chat_display.pack(fill="both", expand=True)

        input_frame = tk.Frame(root, bg="white")
        input_frame.pack(fill="x", padx=12, pady=(6, 12))

        self.user_input = tk.Entry(input_frame)
        self.user_input.pack(side="left", fill="x", expand=True)
        self.user_input.bind("<Return>", self.send_message)

        self.send_btn = tk.Button(input_frame, text="Send", command=self.send_message)
        self.send_btn.pack(side="left", padx=(8, 0))

        self.record_button = tk.Button(
            root,
            text="Click to Record",
            command=self.toggle_recording,
            bg="blue",
            fg="white",
        )
        self.record_button.pack(pady=(0, 12))

        # Hotkey
        keyboard.add_hotkey("ctrl+alt", self.toggle_recording)

        # =========================
        # AUDIO
        # =========================
        self.p = pyaudio.PyAudio()
        self.audio_stream = None
        self.is_recording = False
        self.frames = []

        # Histórico simples
        self.chat_history = []

        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

        self.display_message("Bot: Pronto. Digite ou use Ctrl+Alt para gravar.")

    def toggle_always_on_top(self):
        self.root.attributes("-topmost", self.always_on_top_var.get())

    def display_message(self, message: str):
        self.chat_display.config(state="normal")
        self.chat_display.insert(tk.END, message + "\n")
        self.chat_display.config(state="disabled")
        self.chat_display.see(tk.END)
        self.chat_history.append(message)

    def get_chat_history_text(self) -> str:
        return "\n".join(self.chat_history[-40:])  # limita pra não crescer infinito

    def toggle_recording(self, event=None):
        if self.is_recording:
            self.stop_recording()
            self.record_button.config(text="Click to Record", bg="blue")
        else:
            self.is_recording = True
            self.record_button.config(text="Recording...", bg="red")
            self.start_recording()

    def start_recording(self):
        self.frames = []
        self.audio_stream = self.p.open(
            format=FORMAT,
            channels=CHANNELS,
            rate=RATE,
            input=True,
            frames_per_buffer=CHUNK,
        )
        self.recording_thread = threading.Thread(target=self.record, daemon=True)
        self.recording_thread.start()

    def record(self):
        try:
            while self.is_recording:
                data = self.audio_stream.read(CHUNK, exception_on_overflow=False)
                self.frames.append(data)
        finally:
            # fecha stream com segurança
            try:
                if self.audio_stream:
                    self.audio_stream.stop_stream()
                    self.audio_stream.close()
            except Exception:
                pass
            self.audio_stream = None

            audio_data = b"".join(self.frames)
            if not audio_data:
                self.display_message("Bot: Áudio vazio. Tente de novo.")
                return

            audio_file = io.BytesIO()
            with wave.open(audio_file, "wb") as wf:
                wf.setnchannels(CHANNELS)
                wf.setsampwidth(self.p.get_sample_size(FORMAT))
                wf.setframerate(RATE)
                wf.writeframes(audio_data)

            audio_file.name = "recording.wav"
            transcript = self.transcribe_audio(audio_file)

            if transcript:
                self.display_message("You: " + transcript)
                response = self.get_response(transcript)
                self.display_message("Bot: " + response)
                if self.hear_response_var.get():
                    self.speak_response(response)

    def stop_recording(self):
        self.is_recording = False

    def transcribe_audio(self, audio_file: io.BytesIO) -> str:
        try:
            audio_file.seek(0)
            resp = client.audio.transcriptions.create(
                model="whisper-1",
                file=audio_file,
            )
            return resp.text or ""
        except Exception as e:
            self.display_message(f"Bot: Erro na transcrição: {e}")
            return ""

    def get_response(self, user_message: str) -> str:
        try:
            resp = client.chat.completions.create(
                model="gpt-4o-mini",
                response_format={"type": "json_object"},
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are a helpful assistant.\n"
                            "Your answer must be a JSON.\n"
                            "If it was a regular question, the type is 'normal'.\n"
                            "If the user ask to click or to point to something, the type is 'click'.\n"
                            "The click content must be always in english starting with 'point to the...'\n\n"
                            "Examples:\n"
                            "{'type': 'normal', 'content': 'The response'}\n"
                            "{'type': 'click', 'content': 'point to the ...'}"
                        ),
                    },
                    {"role": "assistant", "content": self.get_chat_history_text()},
                    {"role": "user", "content": user_message},
                ],
            )

            content = resp.choices[0].message.content or "{}"
            data = json.loads(content)

            if data.get("type") == "normal":
                return str(data.get("content", ""))
            else:
                # Aqui você tinha click_on(), mas ele não existe no seu código original.
                # Então vou só retornar a instrução.
                return str(data.get("content", ""))

        except Exception as e:
            return f"Error: {e}"


    def speak_response(self, response_text: str):
        try:
            selected_voice = self.voice_var.get()
            resp = client.audio.speech.create(
                model="tts-1",
                voice=selected_voice,
                input=response_text,
                response_format="wav",
            )

            audio_data = resp.content
            audio_file = io.BytesIO(audio_data)
            audio_file.seek(0)

            wf = wave.open(audio_file, "rb")
            p = pyaudio.PyAudio()
            stream = p.open(
                format=p.get_format_from_width(wf.getsampwidth()),
                channels=wf.getnchannels(),
                rate=wf.getframerate(),
                output=True,
            )

            data = wf.readframes(CHUNK)
            while data:
                stream.write(data)
                data = wf.readframes(CHUNK)

            stream.stop_stream()
            stream.close()
            p.terminate()

        except Exception as e:
            self.display_message(f"Bot: Erro no TTS: {e}")

    def send_message(self, event=None):
        user_message = self.user_input.get().strip()
        if not user_message:
            return
        self.user_input.delete(0, tk.END)

        self.display_message("You: " + user_message)
        response = self.get_response(user_message)
        self.display_message("Bot: " + response)
        if self.hear_response_var.get():
            self.speak_response(response)

    def on_closing(self):
        try:
            keyboard.unhook_all_hotkeys()
        except Exception:
            pass

        try:
            if self.is_recording:
                self.is_recording = False
        except Exception:
            pass

        try:
            if self.audio_stream:
                self.audio_stream.stop_stream()
                self.audio_stream.close()
        except Exception:
            pass

        try:
            self.p.terminate()
        except Exception:
            pass

        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = ChatbotApp(root)
    root.mainloop()
