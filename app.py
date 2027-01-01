import os
import json
import importlib
import streamlit as st
import streamlit.components.v1 as components
import rag_engine
importlib.reload(rag_engine)
from rag_engine import SmartDocRAG
from sample_data import SAMPLES

st.set_page_config(
    page_title="Smart Gov-Scheme & Contract Risk Analyzer",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded"
)

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")

if not GEMINI_API_KEY:
    st.error("⚠️ API Key सापडली नाही. कृपया Settings मध्ये 'GEMINI_API_KEY' सेव्ह करा.")
    st.stop()

st.markdown("""
<style>
    /* फक्त Deploy बटण लपवणे (तीन डॉट्स आणि Dark/Light मोड तसेच राहतील) */
    .stDeployButton, [data-testid="stAppDeployButton"] { display: none !important; }

    header[data-testid="stHeader"] { background: transparent !important; }
    .block-container { padding-top: 1.2rem !important; padding-bottom: 2rem !important; }

    .hero-banner {
        background: linear-gradient(135deg, #1E293B 0%, #1D4ED8 50%, #0EA5E9 100%);
        padding: 24px 28px;
        border-radius: 16px;
        border: 1px solid rgba(255, 255, 255, 0.22);
        color: #FFFFFF !important;
        margin-bottom: 20px;
        box-shadow: 0 10px 25px -5px rgba(29, 78, 216, 0.35);
    }
    .hero-banner h1 {
        color: #FFFFFF !important; margin: 0 !important; padding: 0 !important;
        font-size: 1.9rem !important; font-weight: 800 !important; line-height: 1.3 !important;
        text-shadow: 0 2px 4px rgba(0, 0, 0, 0.25);
    }
    .hero-banner p {
        color: #F1F5F9 !important; margin: 8px 0 0 0 !important; font-size: 1rem !important;
    }
    .badge-row { margin-top: 14px; display: flex; flex-wrap: wrap; gap: 8px; }
    .hero-badge {
        background: rgba(15, 23, 42, 0.45); color: #FFFFFF !important;
        border: 1px solid rgba(255, 255, 255, 0.35); padding: 4px 12px;
        border-radius: 999px; font-size: 0.8rem; font-weight: 600;
    }
    div[data-testid="stHorizontalBlock"] > div:nth-child(1) button {
        background-color: #2E7D32 !important; color: #FFFFFF !important; border: 1px solid rgba(255,255,255,0.2) !important; font-weight: 600 !important;
    }
    div[data-testid="stHorizontalBlock"] > div:nth-child(2) button {
        background-color: #C62828 !important; color: #FFFFFF !important; border: 1px solid rgba(255,255,255,0.2) !important; font-weight: 600 !important;
    }
    div[data-testid="stHorizontalBlock"] > div:nth-child(3) button {
        background-color: #6A1B9A !important; color: #FFFFFF !important; border: 1px solid rgba(255,255,255,0.2) !important; font-weight: 600 !important;
    }
    div[data-testid="stHorizontalBlock"] > div:nth-child(4) button {
        background-color: #1565C0 !important; color: #FFFFFF !important; border: 1px solid rgba(255,255,255,0.2) !important; font-weight: 600 !important;
    }
    div[data-testid="stHorizontalBlock"] button:hover,
    div[data-testid="stHorizontalBlock"] button:focus {
        transform: translateY(-2px); box-shadow: 0 6px 16px rgba(0, 0, 0, 0.3) !important;
        outline: 2px solid #38BDF8 !important;
    }
</style>
""", unsafe_allow_html=True)

def render_speech_button(text: str, language: str):
    if "हिंदी" in language:
        bcp_lang = "hi-IN"
    elif "English" in language:
        bcp_lang = "en-US"
    else:
        bcp_lang = "mr-IN"

    clean_text = text.replace("*", "").replace("#", "").replace("•", "").replace("₹", " रुपये ")
    safe_json_text = json.dumps(clean_text)

    html_code = f"""
    <div style="margin: 4px 0;">
        <button onclick="playVoice()" style="background-color:#2563EB; color:white; border:none; padding:6px 12px; border-radius:6px; cursor:pointer; font-weight:600; font-size:13px; margin-right:6px;">
            🔊 उत्तर ऐका / सुनें (Listen)
        </button>
        <button onclick="window.speechSynthesis.cancel()" style="background-color:#DC2626; color:white; border:none; padding:6px 10px; border-radius:6px; cursor:pointer; font-weight:600; font-size:13px;">
            ⏹️ थांबवा (Stop)
        </button>
    </div>
    <script>
        function playVoice() {{
            window.speechSynthesis.cancel();
            const msg = new SpeechSynthesisUtterance({safe_json_text});
            const voices = window.speechSynthesis.getVoices();
            const targetLang = "{bcp_lang}";
            let chosenVoice = voices.find(v => v.lang.toLowerCase().includes(targetLang.toLowerCase()));
            if (!chosenVoice && (targetLang === "mr-IN" || targetLang === "hi-IN")) {{
                chosenVoice = voices.find(v => v.lang.toLowerCase().includes("hi"));
                msg.lang = "hi-IN";
            }} else {{
                msg.lang = targetLang;
            }}
            if (chosenVoice) {{ msg.voice = chosenVoice; }}
            msg.rate = 0.95;
            window.speechSynthesis.speak(msg);
        }}
        window.speechSynthesis.onvoiceschanged = () => window.speechSynthesis.getVoices();
    </script>
    """
    components.html(html_code, height=42)

st.markdown("""
<div class="hero-banner">
    <h1>📄 Smart Gov-Scheme & Contract Risk Analyzer</h1>
    <p>AI-Powered Multi-Document & Photo Eligibility, Risk & Checklist Evaluation</p>
    <div class="badge-row">
        <span class="hero-badge">🌐 मराठी • English • हिंदी</span>
        <span class="hero-badge">📑 Multi-PDF & Image OCR</span>
        <span class="hero-badge">🔊 Voice Assistant</span>
    </div>
</div>
""", unsafe_allow_html=True)

if "rag_system" not in st.session_state:
    st.session_state.rag_system = SmartDocRAG(api_key=GEMINI_API_KEY)
if "messages" not in st.session_state:
    st.session_state.messages = []
if "doc_ready" not in st.session_state:
    st.session_state.doc_ready = False
if "active_files_key" not in st.session_state:
    st.session_state.active_files_key = ""
if "active_action" not in st.session_state:
    st.session_state.active_action = ""

with st.sidebar:
    st.subheader("📤 UPLOAD PDFs OR PHOTOS")
    uploaded_files = st.file_uploader(
        "Select one or multiple PDFs / Photos",
        type=["pdf", "png", "jpg", "jpeg", "webp"],
        accept_multiple_files=True
    )

    if uploaded_files:
        files_key = ", ".join([f.name for f in uploaded_files])
        if st.session_state.active_files_key != files_key:
            with st.spinner(f"{len(uploaded_files)} फाईल्स वाचून इंडेक्स तयार होत आहे..."):
                success = st.session_state.rag_system.process_multiple_files(uploaded_files)
                if success:
                    st.session_state.doc_ready = True
                    st.session_state.active_files_key = files_key
                    st.session_state.messages = []
                    st.session_state.active_action = ""
                else:
                    st.error("फाईलमधील मजकूर वाचता आला नाही. कृपया स्पष्ट PDF किंवा फोटो अपलोड करा.")

        st.caption("✅ **Uploaded Files:**")
        for f in uploaded_files:
            icon = "🖼️" if f.name.split(".")[-1].lower() in ["png", "jpg", "jpeg", "webp"] else "📄"
            st.markdown(f"- {icon} `{f.name}`")

    st.divider()
    st.subheader("📁 PRE-LOADED SAMPLE DOCUMENTS")
    for sample_name in SAMPLES.keys():
        if st.button(f"📄 {sample_name}", use_container_width=True):
            with st.spinner("नमुना कागदपत्र लोड होत आहे..."):
                formatted_pages = [(sample_name, p_num, txt) for p_num, txt in SAMPLES[sample_name]]
                st.session_state.rag_system.index_text_pages(formatted_pages)
                st.session_state.doc_ready = True
                st.session_state.active_files_key = sample_name
                st.session_state.messages = []
                st.session_state.active_action = ""

    st.divider()
    st.subheader("🌐 RESPONSE LANGUAGE / भाषा")
    selected_lang = st.radio("भाषा निवडा:", ["मराठी (Marathi)", "English", "हिंदी (Hindi)"], index=0, label_visibility="collapsed")

    st.divider()
    if st.session_state.doc_ready:
        st.success(f"🟢 System Status: Ready\n\nActive: {st.session_state.active_files_key}")
    else:
        st.info("🔵 System Status: Upload PDFs/Photos")

if "हिंदी" in selected_lang:
    q_elig = "इन दस्तावेज़ों या योजना के लिए कौन पात्र है और मुख्य शर्तें क्या हैं? कृपया हिंदी में उत्तर दें।"
    q_risk = "इन दस्तावेज़ों में कौन से छिपे हुए जोखिम, जुर्माना, बॉन्ड या कठिन शर्तें (Red Flags) हैं? कृपया हिंदी में बताएं।"
    q_docs = "इस योजना या काम के लिए कौन से आवश्यक दस्तावेज़ (Required Documents) लगेंगे? हिंदी में सूची दें।"
    q_summ = "सभी अपलोड किए गए दस्तावेज़ों का 5 सरल पंक्तियों में सारांश हिंदी में बताएं।"
elif "English" in selected_lang:
    q_elig = "Who is eligible based on these documents and what are the main conditions? Answer in English."
    q_risk = "What are the hidden risks, penalties, bonds, or strict conditions (Red Flags) across these documents? Answer in English."
    q_docs = "List all the required documents needed for this scheme or process in English."
    q_summ = "Provide a 5-line simple summary of all uploaded documents in English."
else:
    q_elig = "या कागदपत्रांनुसार किंवा योजनेसाठी कोण पात्र आहे आणि मुख्य अटी काय आहेत? मराठीत उत्तर द्या."
    q_risk = "या कागदपत्रांमध्ये कोणते छुपे धोके, दंड, बॉण्ड किंवा जाचक अटी (Red Flags) आहेत? मराठीत सांगा."
    q_docs = "या योजनेसाठी किंवा कामासाठी कोणती आवश्यक कागदपत्रे लागतील याची यादी मराठीत द्या."
    q_summ = "सर्व अपलोड केलेल्या कागदपत्रांचा ५ सोप्या ओळींमध्ये सारांश मराठीत सांगा."

st.subheader("⚡ QUICK ACTIONS")
c1, c2, c3, c4 = st.columns(4)

quick_prompt = None
with c1:
    if st.button("✅ Check Eligibility / पात्रता", use_container_width=True):
        quick_prompt = q_elig
        st.session_state.active_action = "✅ Check Eligibility / पात्रता तपासा"
with c2:
    if st.button("⚠️ Find Red Flags / धोके", use_container_width=True):
        quick_prompt = q_risk
        st.session_state.active_action = "⚠️ Find Red Flags / छुपे धोके"
with c3:
    if st.button("📋 Required Docs / कागदपत्रे", use_container_width=True):
        quick_prompt = q_docs
        st.session_state.active_action = "📋 Required Docs / आवश्यक कागदपत्रे"
with c4:
    if st.button("📝 5-Line Summary / सारांश", use_container_width=True):
        quick_prompt = q_summ
        st.session_state.active_action = "📝 5-Line Summary / ५-ओळींत सारांश"

if st.session_state.active_action:
    st.caption(f"🎯 **Selected Mode:** `{st.session_state.active_action}`")

st.divider()

user_query = st.chat_input("प्रश्नाचे उत्तर मिळवण्यासाठी येथे टाईप करा... (Type your question here...)")
if user_query:
    st.session_state.active_action = "💬 Custom Question / थेट प्रश्न"

final_query = quick_prompt if quick_prompt else user_query

if final_query:
    if not st.session_state.doc_ready:
        st.warning("कृपया डाव्या बाजूला PDF किंवा फोटो अपलोड करा किंवा नमुना कागदपत्र निवडा.")
    else:
        st.session_state.messages.append({"role": "user", "content": final_query})
        with st.spinner("अचूक उत्तर शोधत आहे..."):
            answer, sources = st.session_state.rag_system.generate_answer(final_query, selected_lang)
            st.session_state.messages.append({"role": "assistant", "content": answer, "sources": sources, "lang": selected_lang})

for idx, msg in enumerate(st.session_state.messages):
    if msg["role"] == "user":
        _, right_col = st.columns([1, 3])
        with right_col:
            st.info(f"👤 **तुम्ही / User:**\n\n{msg['content']}")
    else:
        left_col, _ = st.columns([4, 1])
        with left_col:
            with st.container(border=True):
                st.markdown("🤖 **AI Analyzer:**")
                st.markdown(msg["content"])
                if "sources" in msg and msg["sources"]:
                    st.warning("📌 **Source:** " + " | ".join(msg["sources"]))
                render_speech_button(msg["content"], msg.get("lang", selected_lang))
                st.download_button("📥 हा रिपोर्ट डाउनलोड करा (.txt)", msg["content"], f"AI_Report_{idx+1}.txt", "text/plain", key=f"dl_{idx}")
