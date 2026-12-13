# =====================================================
# Тэнгэр Трайвэл: энгийн вэб сервер (Python)
# Ажиллуулах: терминалд  python3 server.py  гэж бичнэ.
# Нэмэлт сан суулгах шаардлагагүй.
# =====================================================

import html
import json
import os
import sys
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

import admin
import ai_assistant
import speech_to_text
from config import BASE_DIR, OPENAI_API_KEY as OPENAI_KEY, supabase  # 1. .env-ээс тохиргоо уншина

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

PUBLIC_DIR = BASE_DIR / "public"
# Өөрийн компьютер дээр: http://localhost:3000
# Интернетийн сервер дээр: платформ PORT-ыг өөрөө өгнө, тэгээд гаднаас хандах боломжтой болгоно
PORT = int(os.environ.get("PORT", 3000))
# Сервер дээр гаднаас хандах ёстой тул "" (бүх сүлжээ), өөрийн компьютер дээр зөвхөн localhost
HOST = "" if "PORT" in os.environ else "127.0.0.1"


# 2. Supabase-ээс аяллын жагсаалт авах (түлхүүр зөвхөн сервер дээр үлдэнэ)
def get_trips():
    return supabase("GET", "trips?select=id,name,days,price,description&order=id")


FALLBACK_TRIPS = [
    {
        "id": 1,
        "name": "Говийн гайхамшиг",
        "days": 7,
        "price": 2500000,
        "description": "Хонгорын элс, Ёлын ам, Баянзагаар аялж, тэмээ унана.",
    },
    {
        "id": 2,
        "name": "Хөвсгөл нуурын амралт",
        "days": 5,
        "price": 1800000,
        "description": "Цэнгэг усан нуурын эрэг дээр завиар зугаалж, морь унана.",
    },
    {
        "id": 3,
        "name": "Тэрэлжийн амралт",
        "days": 2,
        "price": 450000,
        "description": "Улаанбаатараас ойрхон, Мэлхий хад үзэж, гэрт хононо.",
    },
]


# 3. Нэг аяллыг карт болгох
def trip_card(trip):
    price = f"{int(float(trip['price'])):,}".replace(",", " ")
    return f"""
          <article class="card trip-card">
            <div class="band"></div>
            <div class="body">
              <span class="pill">{int(trip['days'])} хоног</span>
              <h3>{html.escape(trip['name'])}</h3>
              <p class="desc">{html.escape(trip.get('description') or '')}</p>
              <div class="foot">
                <div class="price"><small>Үнэ</small><strong>{price}₮</strong></div>
                <a class="btn btn-primary" href="#contact">Захиалах</a>
              </div>
            </div>
          </article>"""


def render_home():
    try:
        trips = get_trips()
        cards = "".join(trip_card(t) for t in trips) or \
            '<p class="status">Одоогоор аялал бүртгэгдээгүй байна.</p>'
    except Exception as error:
        print("Supabase алдаа:", error)
        notice = '<p class="status">Supabase холболтгүй тул жишээ аяллуудыг харуулж байна.</p>'
        cards = notice + "".join(trip_card(trip) for trip in FALLBACK_TRIPS)
    page = (PUBLIC_DIR / "index.html").read_text(encoding="utf-8")
    return page.replace("{{TRIPS}}", cards)


# 4. «AI туслах» чатын хуудас (баруун доод буланд цонх дотор харагдана)
WELCOME = "Сайн байна уу! Би Тэнгэр Трайвэлийн AI туслах. Аяллын үнэ, хугацаа, хөтөлбөрийн талаар асуугаарай."
MAX_HISTORY_KEEP = 20  # Чатад хадгалах мессежийн дээд тоо


def render_message(msg):
    css = "msg-user" if msg["role"] == "user" else "msg-bot"
    sources = ""
    if msg.get("sources"):
        pills = "".join(f'<span class="pill">{html.escape(s)}</span>' for s in msg["sources"])
        sources = f'<div class="sources">Эх сурвалж: {pills}</div>'
    return f'<div class="msg {css}"><p>{html.escape(msg["text"])}</p>{sources}</div>'


def render_chat(history):
    messages = [{"role": "assistant", "text": WELCOME}] + history
    # Шинэ мессеж доор харагдахын тулд урвуу дарааллаар зурна (CSS: column-reverse)
    items = "".join(render_message(m) for m in reversed(messages))
    history_json = html.escape(json.dumps(history, ensure_ascii=False))
    return f"""<!doctype html>
<html lang="mn"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="stylesheet" href="/styles/brand.css">
<link rel="stylesheet" href="/styles/chat.css">
</head><body class="chat-page">
  <div class="messages">{items}</div>
  <form method="post" action="/chat" class="chat-form">
    <input type="hidden" name="history" value="{history_json}">
    <input id="chat-question" type="text" name="question" maxlength="{ai_assistant.MAX_QUESTION}" required
           placeholder="Асуултаа бичнэ үү…" autocomplete="off" aria-label="Асуулт" autofocus>
    <button id="voice-button" class="btn btn-secondary voice-button" type="button"
            aria-label="Яриа бичүүлэх" title="Яриа бичүүлэх">🎙</button>
    <button class="btn btn-primary" type="submit">Илгээх</button>
  </form>
  <p id="voice-status" class="voice-status" role="status" aria-live="polite"></p>
  <script>
    (() => {{
      const button = document.getElementById("voice-button");
      const question = document.getElementById("chat-question");
      const status = document.getElementById("voice-status");
      let recorder;
      let stream;
      let chunks = [];

      const resetButton = () => {{
        button.disabled = false;
        button.textContent = "🎙";
        button.setAttribute("aria-label", "Яриа бичүүлэх");
        button.title = "Яриа бичүүлэх";
      }};

      button.addEventListener("click", async () => {{
        if (recorder && recorder.state === "recording") {{
          recorder.stop();
          button.disabled = true;
          button.textContent = "…";
          status.textContent = "Бичлэгийг текст болгож байна…";
          return;
        }}
        if (!navigator.mediaDevices || !window.MediaRecorder) {{
          status.textContent = "Таны хөтөч микрофоноор бичихийг дэмжихгүй байна.";
          return;
        }}
        try {{
          stream = await navigator.mediaDevices.getUserMedia({{ audio: true }});
          const options = MediaRecorder.isTypeSupported("audio/webm;codecs=opus")
            ? {{ mimeType: "audio/webm;codecs=opus" }} : undefined;
          recorder = new MediaRecorder(stream, options);
          chunks = [];
          recorder.ondataavailable = event => {{
            if (event.data.size) chunks.push(event.data);
          }};
          recorder.onerror = () => {{
            stream.getTracks().forEach(track => track.stop());
            resetButton();
            status.textContent = "Бичлэг хийхэд алдаа гарлаа.";
          }};
          recorder.onstop = async () => {{
            stream.getTracks().forEach(track => track.stop());
            const audio = new Blob(chunks, {{ type: recorder.mimeType || "application/octet-stream" }});
            chunks = [];
            try {{
              const response = await fetch("/transcribe", {{
                method: "POST",
                headers: {{ "Content-Type": audio.type }},
                body: audio
              }});
              const result = await response.json();
              if (!response.ok) throw new Error(result.error || "Бичлэгийг текст болгож чадсангүй.");
              question.value = result.text;
              question.focus();
              status.textContent = "Яриаг текст болгож асуултын нүдэнд орууллаа.";
            }} catch (error) {{
              status.textContent = error.message || "Бичлэгийг илгээж чадсангүй.";
            }} finally {{
              resetButton();
            }}
          }};
          recorder.start();
          button.textContent = "■";
          button.setAttribute("aria-label", "Бичлэг зогсоох");
          button.title = "Бичлэг зогсоох";
          status.textContent = "Ярьж эхлээд товчийг дахин дарж зогсооно уу.";
        }} catch (error) {{
          if (stream) stream.getTracks().forEach(track => track.stop());
          status.textContent = error.name === "NotAllowedError"
            ? "Микрофон ашиглах зөвшөөрөл өгөөгүй байна."
            : "Микрофоныг нээж чадсангүй.";
        }}
      }});
    }})();
  </script>
</body></html>"""


def read_history(raw):
    """Хуудаснаас ирсэн чатын түүхийг шалгаж уншина."""
    try:
        items = json.loads(raw or "[]")
        clean = [
            {"role": m["role"], "text": str(m["text"])[:2000],
             "sources": [str(s) for s in m.get("sources", [])][:5]}
            for m in items if m.get("role") in ("user", "assistant")
        ]
        return clean[-MAX_HISTORY_KEEP:]
    except (ValueError, TypeError, KeyError, AttributeError):
        return []


def content_length(handler, limit):
    """Хүсэлтийн хэмжээг аюулгүйгээр уншина (буруу утга ирвэл 0)."""
    try:
        return max(0, min(int(handler.headers.get("Content-Length") or 0), limit))
    except ValueError:
        return 0


# OpenAI-ийн зардлыг хамгаалах: нэг хүн 10 минутад 20-оос олон асуулт асууж болохгүй
CHAT_LIMIT, CHAT_WINDOW = 20, 10 * 60
CHAT_LOG = {}  # ip -> асуусан цагуудын жагсаалт
TRANSCRIPTION_LIMIT = 10
TRANSCRIPTION_LOG = {}


def too_many_questions(ip):
    now = time.time()
    recent = [t for t in CHAT_LOG.get(ip, []) if now - t < CHAT_WINDOW]
    if len(recent) >= CHAT_LIMIT:
        CHAT_LOG[ip] = recent
        return True
    CHAT_LOG[ip] = recent + [now]
    return False


def too_many_transcriptions(ip):
    now = time.time()
    recent = [t for t in TRANSCRIPTION_LOG.get(ip, []) if now - t < CHAT_WINDOW]
    if len(recent) >= TRANSCRIPTION_LIMIT:
        TRANSCRIPTION_LOG[ip] = recent
        return True
    TRANSCRIPTION_LOG[ip] = recent + [now]
    return False


def answer_question(question, history):
    try:
        trips = get_trips()
        text, sources = ai_assistant.ask(question, history, trips, OPENAI_KEY)
    except Exception as error:
        print("AI туслахын алдаа:", error)
        text, sources = "Уучлаарай, түр алдаа гарлаа. Хэсэг хугацааны дараа дахин оролдоно уу.", []
    return {"role": "assistant", "text": text, "sources": sources}


# 5. Хүсэлт хүлээн авч хариулах.
# Зөвхөн public хавтасны файлуудыг үзүүлнэ (.env хэзээ ч гарахгүй).
class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(PUBLIC_DIR), **kwargs)

    def send_html(self, text):
        body = text.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, value, status=200):
        body = json.dumps(value, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def list_directory(self, path):
        # Хавтасны доторх файлын жагсаалтыг гаднаас харуулахгүй
        self.send_error(404)
        return None

    @staticmethod
    def is_admin(path):
        return path == "/admin" or path.startswith("/admin/")

    def do_GET(self):
        path = self.path.split("?")[0]
        if self.is_admin(path):
            admin.handle(self, "GET")
        elif path in ("/", "/index.html"):
            self.send_html(render_home())
        elif path == "/chat":
            self.send_html(render_chat([]))
        else:
            super().do_GET()

    def do_POST(self):
        if self.is_admin(self.path.split("?")[0]):
            admin.handle(self, "POST")
            return
        path = self.path.split("?")[0]
        if path == "/transcribe":
            content_type = self.headers.get("Content-Type", "").lower().split(";", 1)[0]
            if not content_type.startswith("audio/") and content_type != "application/octet-stream":
                self.send_json({"error": "Аудио бичлэгийн формат буруу байна."}, 415)
                return
            length = content_length(self, speech_to_text.MAX_AUDIO_BYTES + 1)
            if length > speech_to_text.MAX_AUDIO_BYTES:
                self.send_json({"error": "Бичлэг 3 МБ-аас их байна."}, 413)
                return
            if not length:
                self.send_json({"error": "Бичлэг хоосон байна."}, 400)
                return
            audio = self.rfile.read(length)
            if len(audio) != length:
                self.send_json({"error": "Бичлэг дутуу ирлээ."}, 400)
                return
            if too_many_transcriptions(self.client_address[0]):
                self.send_json({"error": "Олон удаа бичлэг илгээлээ. 10 минутын дараа дахин оролдоно уу."}, 429)
                return
            try:
                text = speech_to_text.transcribe(audio)
            except speech_to_text.TranscriptionError as error:
                self.send_json({"error": str(error)}, error.status)
                return
            self.send_json({"text": text})
            return
        if path != "/chat":
            self.send_error(404)
            return
        form = parse_qs(self.rfile.read(content_length(self, 100_000)).decode("utf-8", "replace"))
        history = read_history(form.get("history", [""])[0])
        question = form.get("question", [""])[0].strip()[:ai_assistant.MAX_QUESTION]
        if question and too_many_questions(self.client_address[0]):
            history.append({"role": "user", "text": question, "sources": []})
            history.append({"role": "assistant", "sources": [],
                            "text": "Та богино хугацаанд олон асуулт илгээлээ. Хэдэн минутын дараа дахин асуугаарай."})
        elif question:
            history.append({"role": "user", "text": question, "sources": []})
            history.append(answer_question(question, history[:-1]))
        self.send_html(render_chat(history[-MAX_HISTORY_KEEP:]))


if __name__ == "__main__":
    print(f"Website running: http://localhost:{PORT}  (stop: Ctrl+C)")
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
