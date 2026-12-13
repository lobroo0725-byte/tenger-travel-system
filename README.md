# Тэнгэр Трайвэл вэб сайт

Аяллын жагсаалт (Supabase), «AI туслах» чат (OpenAI), админ хэсэгтэй вэб сайт.
Зөвхөн Python-ий стандарт сан ашигладаг: нэмэлт сан суулгах шаардлагагүй.

## Өөрийн компьютер дээр ажиллуулах

1. `.env.example` файлыг хуулж `.env` гэж нэрлээд утгуудаа бөглөнө.
2. Терминалд: `python3 server.py`
3. Хөтчөөр: http://localhost:3000 (админ: http://localhost:3000/admin)

## Интернетэд байршуулах (deploy)

- Python дэмждэг платформ дээр дараах командыг оруулна:
  - **Build Command:** `pip install -r requirements.txt`
  - **Start Command:** `python server.py`
- `Procfile` дахь эхлүүлэх команд: `web: python server.py`.
- Сервер платформын `PORT` хувьсагчийг ашиглаж, бүх сүлжээний хаягаас хүсэлт хүлээн авна.
- `.env` файл байхгүй үед тохиргоог платформын **Environment variables**-оос уншина. Локал ажиллуулахдаа `.env` файлаас уншиж болно.
- `.env` файл GitHub руу орохгүй. Платформын **Environment variables** хэсэгт дараах утгуудыг нэмнэ:
  - `SUPABASE_URL`
  - `SUPABASE_ANON_KEY`: `sb_publishable_...` түлхүүр
  - `SUPABASE_SECRET_KEY`: `sb_secret_...` түлхүүр
  - `OPENAI_API_KEY`
  - `CHIMEGE_TOKEN`: яриаг бичвэр болгох Чимэгэ API токен

## Анх удаа тохируулах

1. Supabase → SQL Editor дээр `supabase_trips.sql`, `supabase_admins.sql` файлуудыг ажиллуулна.
2. Админ нэмэх: `python3 create_admin.py`
