"""Chimege speech-to-text API helper."""

import urllib.error
import urllib.request

from config import CHIMEGE_TOKEN, open_https

MAX_AUDIO_BYTES = 3 * 1024 * 1024
MIN_AUDIO_BYTES = 2 * 1024
CHIMEGE_URL = "https://api.chimege.com/v1.2/transcribe"


class TranscriptionError(Exception):
    def __init__(self, message, status=502):
        super().__init__(message)
        self.status = status


def transcribe(audio):
    if not CHIMEGE_TOKEN:
        raise TranscriptionError("CHIMEGE_TOKEN тохируулаагүй байна.", 503)
    if len(audio) < MIN_AUDIO_BYTES:
        raise TranscriptionError("Бичлэг хэт богино байна. Дахин ярьж бичүүлнэ үү.", 400)
    if len(audio) > MAX_AUDIO_BYTES:
        raise TranscriptionError("Бичлэг 3 МБ-аас их байна. Богино бичлэг хийнэ үү.", 413)

    request = urllib.request.Request(
        CHIMEGE_URL,
        data=audio,
        headers={
            "Content-Type": "application/octet-stream",
            "Punctuate": "true",
            "Token": CHIMEGE_TOKEN,
        },
        method="POST",
    )
    try:
        with open_https(request, timeout=45) as response:
            text = response.read().decode("utf-8").strip()
    except urllib.error.HTTPError as error:
        code = error.headers.get("Error-Code", "")
        if error.code == 400:
            message = {
                "2001": "Бичлэг 3 МБ-аас их байна.",
                "2002": "Бичлэгийн хэмжээ хэт бага байна.",
                "2003": "Бичлэг хэт богино байна.",
                "2004": "Энэ бичлэгийн аудио форматыг танихгүй байна.",
                "2005": "Бичлэгийн форматыг хөрвүүлж чадсангүй.",
            }.get(code, "Бичлэгийг боловсруулах боломжгүй байна.")
            raise TranscriptionError(message, 400) from error
        if error.code == 403:
            raise TranscriptionError("Chimege токен хүчингүй эсвэл идэвхгүй байна.", 502) from error
        if error.code == 503:
            raise TranscriptionError("Chimege үйлчилгээ түр ачаалалтай байна.", 503) from error
        raise TranscriptionError("Chimege үйлчилгээ алдаа буцаалаа.", 502) from error
    except urllib.error.URLError as error:
        raise TranscriptionError("Chimege үйлчилгээтэй холбогдож чадсангүй.", 502) from error

    if not text:
        raise TranscriptionError("Ярианаас текст олдсонгүй. Дахин бичүүлнэ үү.", 422)
    return text
