"""All the words shown on the page, in English and Korean.
To change a sentence, edit it here. To add a language, add a third item to each entry."""
import streamlit as st

LANGUAGES = ["English", "한국어"]

TEXTS = {
    # key: (English, Korean)
    "page_language": ("Page language", "페이지 언어"),
    "title": ("Lecture Summary & Quiz Bot", "강의 요약 & 퀴즈 봇"),
    "tagline": (
        "Turn lecture notes and recordings into a summary and practice questions.",
        "강의 자료와 녹음을 요약과 연습 문제로 바꿔 보세요.",
    ),
    "warning": (
        "AI summaries, quizzes and transcripts can contain mistakes, so check important "
        "details and answers against the actual file. Don't upload private material, "
        "and get permission before recording a lecture.",
        "AI가 만든 요약, 퀴즈, 받아쓰기에는 오류가 있을 수 있으니 중요한 내용과 정답은 "
        "원본 파일과 꼭 대조해 보세요. 개인 정보가 담긴 자료는 올리지 마시고, "
        "강의를 녹음할 때는 먼저 허락을 받으세요.",
    ),
    # login (the login box itself is in account.py)
    "local_mode": (
        "Login is not set up: SUPABASE_URL was not found in the secrets. "
        "This is local test mode, with one shared local history.",
        "로그인이 설정되지 않았습니다: secrets에서 SUPABASE_URL을 찾지 못했습니다. "
        "하나의 로컬 기록을 쓰는 테스트 모드입니다.",
    ),
    "not_allowed": ("This account is not allowed to use the app.", "이 계정은 앱을 사용할 수 없습니다."),
    # tutorial
    "tutorial_title": ("How to use", "사용 방법"),
    "tutorial_body": (
        "1. Choose Documents or Audio. Upload a file, or in Audio mode choose **Record now**.\n"
        "2. Press **Summary**, **Quiz** or **Transcript** (audio only).\n"
        "3. Download anything you want to keep, including your recording.\n"
        "4. Log in to keep a history of your uploads and results. Guests are not saved.",
        "1. 문서 또는 오디오를 고른 뒤 파일을 올리세요. 오디오 모드에서는 **지금 녹음**도 고를 수 있습니다.\n"
        "2. **요약**, **퀴즈**, **받아쓰기**(오디오만) 버튼을 누르세요.\n"
        "3. 보관하고 싶은 결과와 녹음은 다운로드하세요.\n"
        "4. 로그인하면 업로드와 결과 기록이 저장됩니다. 게스트는 저장되지 않습니다.",
    ),
    "dont_show": ("Don't show this again", "다시 보지 않기"),
    "got_it": ("Got it", "확인"),
    # main page
    "no_key_info": (
        "No saved API key found. Add it to .streamlit/secrets.toml, or paste it below for now.",
        "저장된 API 키가 없습니다. .streamlit/secrets.toml에 추가하거나, 우선 아래에 붙여넣으세요.",
    ),
    "api_key_label": ("Gemini API key", "Gemini API 키"),
    "upload_type": ("Upload type", "업로드 종류"),
    "Documents": ("Documents", "문서"),
    "Audio": ("Audio", "오디오"),
    "upload_material": ("Upload lecture material", "강의 자료 업로드"),
    "answer_language": ("Answer language", "답변 언어"),
    "speed": ("Speed", "속도"),
    "Fast": ("Fast", "빠르게"),
    "Detailed": ("Detailed", "자세히"),
    "could_not_read": ("Could not read this file: {error}", "이 파일을 읽을 수 없습니다: {error}"),
    "no_text": (
        "No text found. This PDF may be scanned images, which this app cannot read.",
        "글자를 찾지 못했습니다. 스캔한 이미지 PDF일 수 있으며, 이 앱은 읽을 수 없습니다.",
    ),
    "chars_read": ("{count:,} characters read", "{count:,}자를 읽었습니다"),
    "long_file": (
        "Long file: only the first {count:,} characters will be used.",
        "긴 파일입니다. 처음 {count:,}자만 사용합니다.",
    ),
    # marked parts
    "limits_title": ("How marked-part detection works, and its limits", "표시한 부분 감지 방법과 한계"),
    "marks_found": ("Marked parts found: {count}", "찾은 표시 부분: {count}개"),
    "marks_caption": (
        "Found automatically. This may be incomplete or include design elements, so please check it.",
        "자동으로 찾은 결과입니다. 빠진 것이 있거나 디자인 요소가 섞여 있을 수 있으니 확인해 주세요.",
    ),
    "col_where": ("Where", "위치"),
    "col_type": ("Type", "종류"),
    "col_text": ("Text", "내용"),
    "col_comment": ("Comment", "메모"),
    "no_marks": (
        "No highlights, underlines or colored text were found.",
        "형광펜, 밑줄, 색깔 글자를 찾지 못했습니다.",
    ),
    "focus_label": ("Focus on marked parts", "표시한 부분 중심으로"),
    "focus_help": (
        "Adds the list of marked parts to the request, so the summary includes them and about "
        "half of the quiz questions are based on them. Crossed-out text is not emphasized.",
        "찾은 표시 부분 목록을 함께 보내서, 요약에 포함하고 퀴즈 문제의 절반 정도를 "
        "그 부분에서 냅니다. 취소선이 그어진 글은 강조하지 않습니다.",
    ),
    "images_label": (
        "Also let Gemini look at the page images (slower)",
        "Gemini가 페이지 이미지도 함께 보기 (느림)",
    ),
    "images_help": (
        "Sends the PDF itself to Gemini, so it can also see how the pages look. This is slower "
        "and uses more of your free quota, but helps with scanned pages and marks drawn on top "
        "of the page, such as circles from a flattened export. PDFs over 15 MB can't use it.",
        "PDF 파일 자체를 Gemini에 보내서 페이지 모양도 볼 수 있게 합니다. 더 느리고 무료 "
        "사용량을 더 쓰지만, 스캔한 페이지나 페이지 위에 그려진 표시(이미지로 합쳐진 PDF의 "
        "동그라미 등)에 도움이 됩니다. 15MB가 넘는 PDF는 사용할 수 없습니다.",
    ),
    "pdf_too_large": (
        "This PDF is too large for page-image reading (limit 15 MB).",
        "이 PDF는 페이지 이미지 읽기에 쓰기에는 너무 큽니다 (최대 15MB).",
    ),
    "limits_text": (
        """
**What is detected**
- **PDF marks added in PDF apps:** highlights, underlines, wavy underlines, crossed-out text, circles, boxes, pen marks and your comments
- **Marks that are part of the page itself:** colored highlights and underlines
- **Fonts:** colored text, such as red
- **Markdown:** `==text==`, `<mark>`, `<u>` and colored `<span>` or `<font>` text

**Limitations**
- Black or gray drawn underlines are ignored, to avoid mistaking table lines for underlines.
- Colored slide designs, banners and blue links can appear as marks, so check the table.
- Circles from a flattened export are found only with the page-image option.
- If your PDF app saves marks as pictures instead of real PDF marks, the table may be empty.
- The result is automatic and may be incomplete, so it's worth a quick check.
""",
        """
**감지하는 것**
- **PDF 앱에서 추가한 표시:** 형광펜, 밑줄, 물결 밑줄, 취소선, 동그라미, 네모, 펜 필기, 메모
- **페이지 자체에 포함된 표시:** 색칠된 형광펜과 밑줄
- **글꼴:** 빨간색 같은 색깔 글자
- **마크다운:** `==글자==`, `<mark>`, `<u>`, 색이 지정된 `<span>` 또는 `<font>`

**한계**
- 검은색·회색 밑줄은 표의 선과 헷갈릴 수 있어 무시합니다.
- 색이 들어간 슬라이드 디자인, 배너, 파란 링크가 표시로 나타날 수 있으니 표를 확인하세요.
- 이미지로 합쳐진 PDF의 동그라미는 '페이지 이미지 보기' 옵션으로만 찾을 수 있습니다.
- PDF 앱이 표시를 진짜 PDF 표시가 아닌 그림으로 저장하면 표가 비어 있을 수 있습니다.
- 자동 감지라서 빠진 것이 있을 수 있으니 한 번 확인해 보세요.
""",
    ),
    # results
    "Summary": ("Summary", "요약"),
    "Quiz": ("Quiz", "퀴즈"),
    "Transcript": ("Transcript", "받아쓰기"),
    "download": ("Download {name}", "{name} 다운로드"),
    "download_pdf": ("Download {name} (PDF)", "{name} PDF 다운로드"),
    "pdf_failed": ("PDF export failed: {error}", "PDF 내보내기에 실패했습니다: {error}"),
    "pdf_footer": (
        "AI-generated. Check important details against the original.",
        "AI가 만든 내용입니다. 중요한 내용은 원본과 대조해 확인하세요.",
    ),
    "Flashcards": ("Flashcards", "플래시카드"),
    "card_of": ("Card {number} of {total}", "{total}장 중 {number}번째 카드"),
    "prev": ("← Previous", "← 이전"),
    "next": ("Next →", "다음 →"),
    "show_answer": ("Show answer", "정답 보기"),
    "show_question": ("Show question", "문제 보기"),
    "answer_label": ("Answer", "정답"),
    "no_cards": ("No flashcards could be shown.", "표시할 플래시카드가 없습니다."),
    "need_key": ("An API key is needed first.", "먼저 API 키가 필요합니다."),
    "guest_limit": ("Guest limit reached. Please log in to keep going.", "게스트 사용 한도에 도달했습니다. 계속하려면 로그인해 주세요."),
    "working": ("Working... long files take longer.", "작업 중... 긴 파일은 더 오래 걸립니다."),
    "request_failed": ("Gemini request failed: {error}", "Gemini 요청에 실패했습니다: {error}"),
    "save_failed": ("The result could not be saved to your history: {error}", "결과를 기록에 저장하지 못했습니다: {error}"),
    # audio
    "audio_source": ("Audio source", "오디오 입력 방식"),
    "Upload a file": ("Upload a file", "파일 업로드"),
    "Record now": ("Record now", "지금 녹음"),
    "upload_recording": ("Upload a recording", "녹음 파일 업로드"),
    "record_prompt": (
        "Press the microphone to start, and press stop when done",
        "마이크 버튼을 눌러 녹음을 시작하고, 끝나면 정지 버튼을 누르세요",
    ),
    "save_recording": ("Save this recording", "이 녹음 저장"),
    # history
    "history": ("History", "기록"),
    "new_upload": ("➕ New upload", "➕ 새 업로드"),
    "nothing_saved": ("Nothing saved yet.", "아직 저장된 것이 없습니다."),
    "showing_newest": ("Showing the newest {shown} of {total}.", "전체 {total}개 중 최신 {shown}개를 보여줍니다."),
    "back": ("← Back to new upload", "← 새 업로드로 돌아가기"),
    "title_label": ("Title", "제목"),
    "save_title": ("Save title", "제목 저장"),
    "download_original": ("Download the original file", "원본 파일 다운로드"),
    "original_too_large": ("The original file was too large to keep.", "원본 파일이 너무 커서 보관하지 않았습니다."),
    "delete_expander": ("Delete this item", "이 항목 삭제"),
    "sure": ("I'm sure. This cannot be undone.", "확실합니다. 되돌릴 수 없습니다."),
    "delete": ("Delete", "삭제"),
}


def t(key, **values):
    """The text for this key in the chosen page language."""
    index = 1 if st.session_state.get("lang") == "한국어" else 0
    text = TEXTS[key][index]
    return text.format(**values) if values else text


def default_language():
    """Korean if the browser is set to Korean, otherwise English."""
    try:
        locale = st.context.locale or ""
    except Exception:
        locale = ""
    return "한국어" if locale.lower().startswith("ko") else "English"
