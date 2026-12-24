# Lecture Summary & Quiz Bot

A small web app that turns lecture material into a **summary**, a **practice quiz** and (for recordings) a **transcript**, using Google's Gemini AI.

- **Documents mode:** PDF and Markdown (`.md`) files
- **Audio mode:** upload `mp3`, `m4a`, `wav`, `aac`, `ogg`, `flac`, or record directly in the page
- **Marked parts:** finds highlights, underlines, circles, pen marks and colored text, and gives them extra weight
- **Fast / Detailed** model choice, and answers in English, Korean or Japanese
- **Page language** switch (English / 한국어) in the sidebar; it starts from your browser's language
- **Email + password login** (Supabase) with a per-user **history** (rename, reopen, delete), plus a **guest mode** that saves nothing

> AI output can contain mistakes. Check important details and answers against the original file or recording.

---

## 1. Files

```
quiz-bot/
├── app.py            The page: title, login, switch, buttons, results
├── documents.py      Reads PDF/Markdown, finds marked parts, asks Gemini
├── audio.py          Handles recordings: upload/record, summary, quiz, transcript
├── account.py        Login box (Supabase email + password)
├── history.py        Saves and shows each logged-in user's past work
├── texts.py          Every sentence shown on the page, in English and Korean
├── pdf_export.py     Turns results into downloadable PDF files
├── flashcards.py     Makes flashcards from a quiz and shows them one by one
├── result_view.py    Shows one result with its download buttons
├── fonts/            (optional) a Korean font file for PDFs, e.g. Nanum Gothic
├── requirements.txt  Tools the app needs
├── README.md         This guide
├── .streamlit/
│   ├── secrets.toml  Your API key and login settings (PRIVATE)
│   └── config.toml   Colors (optional)
└── history_data/     Created automatically; saved history (PRIVATE)
```

## 2. First-time setup

1. Install [Python 3](https://www.python.org/downloads/) (on Windows, tick **Add python.exe to PATH**) and [VS Code](https://code.visualstudio.com/).
2. Put the project files in one folder and open it in VS Code (**File → Open Folder**).
3. Open a terminal (**Terminal → New Terminal**) and install the tools:
   ```
   python -m pip install -r requirements.txt
   ```
   On a Mac, use `python3` instead of `python`.
4. Get a free key from [Google AI Studio](https://aistudio.google.com/).
5. Create the folder `.streamlit`, and inside it a file `secrets.toml`:
   ```toml
   GEMINI_API_KEY = "paste-your-key-here"
   ```
   (Login settings are added in section 6. Without them the app runs on your computer as one local user.)
6. (Optional) Create `.streamlit/config.toml` for the colors:
   ```toml
   [theme]
   base = "light"
   primaryColor = "#4F46E5"
   backgroundColor = "#F8FAFC"
   secondaryBackgroundColor = "#EEF2FF"
   textColor = "#1E293B"
   ```

## 3. Run it

```
python -m streamlit run app.py
```

Stop it with `Ctrl + C`. In VS Code you can also press **F5** after creating `.vscode/launch.json`:

```json
{
  "version": "0.2.0",
  "configurations": [
    {
      "name": "Run quiz bot",
      "type": "debugpy",
      "request": "launch",
      "module": "streamlit",
      "args": ["run", "${workspaceFolder}/app.py"],
      "console": "integratedTerminal"
    }
  ]
}
```

## 4. Using the app

**Documents**
1. Choose **Documents** and upload a PDF or `.md` file.
2. Open **Marked parts found** to check what was detected.
3. Press **Summary** or **Quiz**. After a quiz, a **Flashcards** button appears.

**Audio**
1. Choose **Audio**, then **Upload a file** or **Record now**.
2. Press **Summary**, **Quiz** or **Transcript**.
3. Save long recordings (**Save this recording**), because refreshing the page can lose them.

**Settings on the page**
- **Answer language:** English, Korean or Japanese (transcripts stay in the spoken language)
- **Speed:** Fast is quicker and lighter; Detailed is slower but more careful

**Flashcards:** after you make a quiz, press **Flashcards** to turn it into cards. Use **Show answer** and **Next** to practice. Flashcards are saved to your history like other results, and can be downloaded as Markdown or PDF.

**Downloads:** every result has a Markdown and a PDF download button.

## 5. Marked-part detection (Documents mode)

| Where | What is found |
|---|---|
| PDF marks added in PDF apps | highlights, underlines, wavy underlines, crossed-out text, circles, boxes, pen marks, comments |
| Marks that are part of the page | colored highlights and underlines |
| Fonts | colored text, such as red |
| Markdown | `==text==`, `<mark>`, `<u>`, colored `<span>` / `<font>` |

Two checkboxes:
- **Focus on marked parts** (on by default): the summary includes the marked parts and about half of the quiz questions are based on them. Crossed-out text is not emphasized.
- **Also let Gemini look at the page images:** sends the PDF itself so Gemini can see how pages look. Slower and uses more quota, but helps with scanned pages and flattened circles. PDFs over 15 MB can't use it.

**Limitations**
- Black or gray drawn underlines are ignored, to avoid mistaking table lines for underlines.
- Colored slide designs, banners and blue links can appear as marks.
- Circles from a flattened export are only found with the page-image option.
- If a PDF app saves marks as pictures, the table may be empty.
- Detection is automatic and may be incomplete.

## 5a. PDF export

Every result has a **Markdown** and a **PDF** download button. PDFs are made by `pdf_export.py` (headings, bullets, numbered lists, tables, bold and italic are kept; emoji are removed).

**Korean in PDFs:** the PDF needs a font that contains Korean letters. Without any setup it uses PDF's built-in Korean font, which relies on the font of the program that opens the PDF. That works on most computers and phones, but letter spacing can look uneven, and it may fail on a device with no Korean font. For a PDF that looks the same everywhere, add a font file:

1. Download **Nanum Gothic** (free, open license) from [Google Fonts](https://fonts.google.com/specimen/Nanum+Gothic) with **Get font → Download all**, and unzip it.
2. Create a folder `fonts` next to `app.py` and copy `NanumGothic-Regular.ttf` and `NanumGothic-Bold.ttf` into it.
3. Restart the app. If your app is online, upload the `fonts` folder to GitHub too.

## 5b. Page language

The sidebar has a **Page language** menu (English / 한국어). It starts from the browser's language. All page text lives in `texts.py`, one entry per sentence, as `"key": ("English", "Korean")`. To change a sentence or the page title, edit it there. To add a language, add its name to `LANGUAGES` and a third item to every entry.

The page language is separate from **Answer language**, which controls the language of summaries and quizzes. Marked-part types in the table (such as "highlight") stay in English.

## 6. Login, guests and history

Login is an email + password box in the sidebar, handled by `account.py` and [Supabase](https://supabase.com/). This app never stores passwords itself.

| | Logged in | Guest |
|---|---|---|
| History | Saved per person: original file (up to 25 MB) and results | Nothing saved |
| Tutorial "Don't show again" | Remembered | Until the page closes |

Settings at the top of `app.py`:

| Setting | Meaning |
|---|---|
| `ALLOW_GUESTS` | `True`: use without login. `False`: login required |
| `MAX_GUEST_REQUESTS` | Requests per guest visit (resets on refresh, so it's not strict) |
| `ALLOWED_EMAILS` | Only these emails may use the app. Empty = any account |
| `FAST_MODEL`, `DETAILED_MODEL` | Gemini models. If "model not found", try another |
| `ACCENT` | Button color |

**Without `SUPABASE_URL` in secrets**, the app treats you as one local user with history. This is for testing on your own computer only.

**Good to know:** this login lives in the page session, so refreshing the page or opening a new tab logs you out. Log in again; your history is kept.

### Setting up Supabase login
1. Create a free project at [supabase.com](https://supabase.com/).
2. In the project's API settings, copy the **Project URL** and the **anon / public key** (newer projects may call it the "publishable" key). **Never use the `service_role` key** in this app.
3. Make sure the **Email** sign-in method is on, and set the **Site URL** (under URL configuration) to your app's address, because confirmation emails link there. While testing, you can turn off email confirmation.
4. Add to `.streamlit/secrets.toml`:
   ```toml
   GEMINI_API_KEY = "your-key"
   SUPABASE_URL = "https://your-project.supabase.co"
   SUPABASE_KEY = "your-anon-public-key"
   ```
5. Run `python -m pip install -r requirements.txt` again (it now includes `supabase`).

The page language and `account.py` share one setting (`lang`), so the login box follows the language menu.

## 7. Putting it online (free)

1. Create a [GitHub](https://github.com/) repository and upload `app.py`, `documents.py`, `audio.py`, `history.py`, `account.py`, `texts.py`, `requirements.txt` and `.streamlit/config.toml`.
2. **Never upload** `.streamlit/secrets.toml`, `history_data/` or `.hide_tutorial_*` files. If you use Git, put this in a `.gitignore` file:
   ```
   .streamlit/secrets.toml
   history_data/
   .hide_tutorial_*
   ```
   (Uploading through the GitHub website ignores `.gitignore`, so just don't select those files.)
3. On [Streamlit Community Cloud](https://share.streamlit.io/), choose **Create app**, pick the repository and `app.py`.
4. Under **Advanced settings → Secrets**, paste your `secrets.toml`.

**Before publishing:** make sure `SUPABASE_URL` and `SUPABASE_KEY` are in the secrets. Without them, everyone would share one history.

### Your own domain name (like www.example.com)

Streamlit Community Cloud does **not** support custom domains. You can choose a free name like `yourname.streamlit.app` under the app's **Settings → General**. If you buy a domain, pointing its DNS at Community Cloud won't work (you may see errors such as `InvalidDNSError`). To use your own domain, host the app on a service that supports Python apps with custom domains (for example Render, Railway, Fly.io or Google Cloud Run), then add the domain and the DNS records that service shows you. Afterwards, set the Supabase **Site URL** to the new address.

## 8. Privacy and cost

- Uploaded material is sent to Google's Gemini. On the free tier, Google may use it to improve its products, so **don't upload private material**.
- Recordings are deleted from Google after each request.
- Saved history is stored in `history_data/` on the machine running the app, so the app's owner can read it. Tell users what is kept.
- On the free online host, `history_data/` can be erased when the app restarts. Permanent history needs a database.
- Guests use **your** API quota. Set `ALLOW_GUESTS = False` for strict control.
- Get permission before recording a lecture.

## 9. Troubleshooting

| Problem | Try |
|---|---|
| `No module named ...` | Run the install command again; in VS Code choose **Python: Select Interpreter** |
| "model not found" | Change `FAST_MODEL` / `DETAILED_MODEL` in `app.py` |
| Very slow or no answer | Use a short file and **Fast**; very long files are cut at 100,000 characters |
| Online app: `ImportError` for `google` | Check `requirements.txt` on GitHub has all four lines (`streamlit`, `google-genai`, `pymupdf`, `supabase`), then use **Manage app → Reboot app** and read the install log |
| PDF shows boxes instead of Korean letters | Add a font file to the `fonts` folder (see section 5a) |
| `No module named pip` (Windows) | Your terminal is using the wrong Python (for example MSYS2). Use the Python from python.org through the launcher: `py -m pip install -r requirements.txt` and `py -m streamlit run app.py` |
| `.m4a` fails | Convert it to MP3 and try again |
| "No text found" in a PDF | It may be scanned images; try the page-image checkbox |
| Marks missing | See the limitations in section 5; try the page-image checkbox |
| Microphone doesn't work | Allow it in the browser; use `localhost` or an `https` address |
| Login error | Check `SUPABASE_URL` / `SUPABASE_KEY`, that email sign-in is on, and that you confirmed the email |
| Settings reset after replacing `app.py` | Copy your settings from the old file |

## 10. Possible next steps

- Permanent history in an online database
- Choosing which pages to summarize
