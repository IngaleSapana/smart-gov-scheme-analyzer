import io
import fitz
from PIL import Image
from pypdf import PdfReader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from sklearn.feature_extraction.text import TfidfVectorizer
from rank_bm25 import BM25Okapi
from google import genai

class SmartDocRAG:
    def __init__(self, api_key: str):
        self.client = genai.Client(api_key=api_key.strip())
        self.model_name = "gemini-3.5-flash-lite"
        self.vectorizer = TfidfVectorizer()
        self.tfidf_matrix = None
        self.chunks_data = []
        self.bm25 = None

    def index_text_pages(self, pages_list):
        """अनेक कागदपत्रे किंवा फोटोंचा एकत्रित इंडेक्स तयार करणे"""
        splitter = RecursiveCharacterTextSplitter(chunk_size=400, chunk_overlap=50)
        self.chunks_data = []

        for doc_name, page_num, text in pages_list:
            if text and text.strip():
                for chunk in splitter.split_text(text):
                    self.chunks_data.append({"text": chunk, "page": page_num, "source": doc_name})

        if not self.chunks_data:
            return False

        texts = [item["text"] for item in self.chunks_data]
        self.tfidf_matrix = self.vectorizer.fit_transform(texts)
        tokenized_corpus = [doc.lower().split() for doc in texts]
        self.bm25 = BM25Okapi(tokenized_corpus)
        return True

    def process_multiple_files(self, uploaded_files):
        """एकाच वेळी अनेक PDF किंवा फोटो वाचणे"""
        all_pages = []
        for f in uploaded_files:
            doc_name = f.name
            ext = doc_name.split(".")[-1].lower()
            file_bytes = f.getvalue()

            if ext == "pdf":
                reader = PdfReader(io.BytesIO(file_bytes))
                pdf_pages = []
                for i, page in enumerate(reader.pages, start=1):
                    text = page.extract_text()
                    if text and len(text.strip()) > 30:
                        pdf_pages.append((doc_name, i, text))

                if not pdf_pages:
                    doc = fitz.open(stream=file_bytes, filetype="pdf")
                    for i in range(min(5, len(doc))):
                        pix = doc[i].get_pixmap(dpi=150)
                        img = Image.open(io.BytesIO(pix.tobytes("png")))
                        ocr_res = self.client.models.generate_content(
                            model=self.model_name,
                            contents=["Extract all Marathi, Hindi, and English text accurately from this document image:", img]
                        )
                        if ocr_res.text:
                            pdf_pages.append((doc_name, i + 1, ocr_res.text))
                all_pages.extend(pdf_pages)
            else:
                img = Image.open(io.BytesIO(file_bytes))
                ocr_res = self.client.models.generate_content(
                    model=self.model_name,
                    contents=["Extract all Marathi, Hindi, and English text, numbers, dates, and conditions accurately from this document photo:", img]
                )
                if ocr_res.text and ocr_res.text.strip():
                    all_pages.append((doc_name, 1, ocr_res.text))

        return self.index_text_pages(all_pages)

    def hybrid_search_and_rerank(self, query: str):
        if not self.chunks_data:
            return []

        q_vec = self.vectorizer.transform([query])
        vec_scores = (self.tfidf_matrix @ q_vec.T).toarray().flatten()
        top_vec = sorted(range(len(vec_scores)), key=lambda i: vec_scores[i], reverse=True)[:4]

        bm25_scores = self.bm25.get_scores(query.lower().split())
        top_bm25 = sorted(range(len(bm25_scores)), key=lambda i: bm25_scores[i], reverse=True)[:4]

        combined_indices = list(dict.fromkeys(top_vec + top_bm25))[:3]
        return [self.chunks_data[i] for i in combined_indices]

    def generate_answer(self, query: str, language: str):
        top_chunks = self.hybrid_search_and_rerank(query)
        if not top_chunks:
            return "कृपया आधी कागदपत्रे (PDF किंवा फोटो) अपलोड करा किंवा डाव्या बाजूला नमुना निवडा.", []

        context_text = ""
        sources = set()
        for c in top_chunks:
            context_text += f"[{c['source']} - Page {c['page']}]: {c['text']}\n\n"
            sources.add(f"{c['source']} (Page {c['page']})")

        if "मराठी" in language:
            lang_instruction = "CRITICAL: Translate and write the ENTIRE final answer strictly in pure, simple Marathi (मराठी)."
        elif "हिंदी" in language:
            lang_instruction = "CRITICAL: Translate and write the ENTIRE final answer strictly in pure, simple Hindi (हिंदी देवनागरी लिपि में)."
        else:
            lang_instruction = "CRITICAL: Translate and write the ENTIRE final answer strictly in clear, simple English."

        prompt = f"""
        You are an expert Government Scheme and Contract Risk Analyzer.
        Answer ONLY using the provided context. Do not add outside assumptions.
        Use bullet points for clarity and add a warning note (⚠️) if there are critical conditions, deadlines, or hidden risks.

        {lang_instruction}

        Context:
        {context_text}

        User Question: {query}
        """

        response = self.client.models.generate_content(model=self.model_name, contents=prompt)
        return response.text, list(sources)
