import streamlit as st
import google.generativeai as genai
import datetime
import PyPDF2

# --- پیکربندی صفحه ---
st.set_page_config(page_title="Knowledge Engine v1.0", page_icon="📚", layout="wide")

# --- استایل‌های اختصاصی ---
st.markdown("""
    <style>
    @import url('https://cdn.jsdelivr.net/gh/rastikerdar/vazirmatn@v33.003/Vazirmatn-font-face.css');
    html, body, [class*="css"] {
        font-family: 'Vazirmatn', sans-serif;
        direction: rtl;
        text-align: right;
    }
    .main-header {
        text-align: center;
        color: #E2E8F0;
        background: linear-gradient(90deg, #1E293B, #0F172A);
        padding: 2rem;
        border-radius: 15px;
        margin-bottom: 2rem;
        border: 1px solid #334155;
    }
    .stat-card {
        background-color: #1E293B;
        padding: 1.5rem;
        border-radius: 10px;
        text-align: center;
        border: 1px solid #334155;
    }
    .stat-number {
        font-size: 2.5rem;
        font-weight: bold;
        color: #38BDF8;
    }
    </style>
""", unsafe_allow_html=True)

# --- دریافت امن کلید API ---
# اینجا از ایجاد NameError جلوگیری می‌شود
try:
    API_KEY = st.secrets["GEMINI_API_KEY"]
except (KeyError, FileNotFoundError):
    API_KEY = ""

if not API_KEY:
    st.error("⚠️ کلید API در تنظیمات (st.secrets) یافت نشد. لطفاً در Streamlit Cloud متغیر GEMINI_API_KEY را تنظیم کنید.")
    st.stop()

genai.configure(api_key=API_KEY)

# --- متغیرهای State ---
if "chat_logs" not in st.session_state:
    st.session_state.chat_logs = []
if "doc_content" not in st.session_state:
    st.session_state.doc_content = ""

# --- تابع استخراج متن از PDF ---
def extract_text_from_pdf(file):
    try:
        pdf_reader = PyPDF2.PdfReader(file)
        text = ""
        for page in pdf_reader.pages:
            extracted = page.extract_text()
            if extracted:
                text += extracted + "\n"
        return text
    except Exception as e:
        return f"خطا در خواندن فایل PDF: {str(e)}"

# --- هدر اصلی ---
st.markdown("""
<div class="main-header">
    <span style='background:#1E293B; padding:5px 15px; border-radius:20px; font-size:0.8rem; border:1px solid #38BDF8; color:#38BDF8;'>Knowledge Engine v1.0</span>
    <h1 style='margin-top:15px;'>سامانه پاسخگویی هوشمند به اسناد (PDF و متنی)</h1>
    <p style='color:#94A3B8;'>پاسخ دقیق مستخرج از آیین‌نامه‌ها و کاتالوگ‌ها به همراه ارجاع صریح به فصل مرجع.</p>
</div>
""", unsafe_allow_html=True)

# --- ایجاد تب‌ها ---
tab1, tab2 = st.tabs(["💬 پنجره گفتگوی کاربر", "📊 داشبورد تحلیل و مانیتورینگ مدیر"])

# --- تب 1: گفتگوی کاربر ---
with tab1:
    st.info("💡 فایل متنی (.txt / .md) یا فایل PDF خود را آپلود کنید.")
    
    uploaded_file = st.file_uploader("آپلود سند مرجع", type=["txt", "md", "pdf"])
    
    if uploaded_file is not None:
        if uploaded_file.name.endswith(".pdf"):
            st.session_state.doc_content = extract_text_from_pdf(uploaded_file)
        else:
            st.session_state.doc_content = uploaded_file.getvalue().decode("utf-8")
        st.success("✅ سند با موفقیت بارگذاری و خوانده شد.")
    
    user_question = st.text_input("❓ سوال خود را بپرسید (مثال: شرایط گارانتی چطور است؟):")
    
    if st.button("ارسال سوال", type="primary"):
        if not st.session_state.doc_content:
            st.warning("⚠️ لطفاً ابتدا یک سند آپلود کنید.")
        elif not user_question:
            st.warning("⚠️ لطفاً سوال خود را بنویسید.")
        else:
            with st.spinner("در حال تحلیل سند و جستجوی پاسخ..."):
                prompt = f"""
                شما یک دستیار هوشمند سازمانی هستید. وظیفه شما پاسخ به سوال کاربر **صرفاً بر اساس متن سند زیر** است.
                قوانین مهم:
                1. اگر پاسخ در سند نیست، بگو "در این سند به این موضوع اشاره نشده است" و هیچ اطلاعاتی از خودت نساز (No Hallucination).
                2. پاسخ باید محترمانه، روان و به زبان فارسی باشد.
                3. در انتهای پاسخ، در یک خط جدید و با فرمت دقیق، به بخش یا فصل مربوطه ارجاع بده.
                4. در انتهای خروجی، موضوع اصلی سوال را در یک کلمه یا عبارت کوتاه روبروی تگ TAG: بنویس (برای تحلیل مدیر). مثال: TAG: گارانتی
                
                متن سند مرجع:
                {st.session_state.doc_content}
                
                سوال کاربر: {user_question}
                """
                
                try:
                    model = genai.GenerativeModel('gemini-3.5-flash-lite')
                    response = model.generate_content(prompt)
                    answer = response.text
                    
                    # جدا کردن تگ موضوع برای لاگ
                    tag = "نامشخص"
                    if "TAG:" in answer:
                        parts = answer.split("TAG:")
                        answer_display = parts[0].strip()
                        tag = parts[1].strip()
                    else:
                        answer_display = answer
                    
                    # ذخیره در تاریخچه
                    st.session_state.chat_logs.append({
                        "time": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        "question": user_question,
                        "answer": answer_display,
                        "tag": tag
                    })
                    
                    st.success("پاسخ شما:")
                    st.markdown(f"""
                    <div style="background-color:#1E293B; padding:20px; border-radius:10px; border-right:4px solid #38BDF8;">
                        {answer_display}
                    </div>
                    """, unsafe_allow_html=True)
                    
                except Exception as e:
                    st.error(f"خطا در ارتباط با هوش مصنوعی: {e}")

# --- تب 2: داشبورد مدیر ---
with tab2:
    st.subheader("📊 آمار و تحلیل پرسش‌ها")
    
    if not st.session_state.chat_logs:
        st.info("هنوز هیچ تعاملی ثبت نشده است.")
    else:
        total_queries = len(st.session_state.chat_logs)
        tags = [log["tag"] for log in st.session_state.chat_logs]
        
        # شمارش تگ‌ها
        tag_counts = {}
        for t in tags:
            tag_counts[t] = tag_counts.get(t, 0) + 1
            
        most_popular_topic = max(tag_counts, key=tag_counts.get)
        
        col1, col2 = st.columns(2)
        with col1:
            st.markdown(f"""
            <div class="stat-card">
                <p style="color:#94A3B8; margin-bottom:0;">تعداد کل پرسش‌ها</p>
                <p class="stat-number">{total_queries}</p>
            </div>
            """, unsafe_allow_html=True)
        with col2:
            st.markdown(f"""
            <div class="stat-card">
                <p style="color:#94A3B8; margin-bottom:0;">پرمخاطب‌ترین موضوع</p>
                <p class="stat-number" style="font-size:1.8rem; color:#A78BFA;">{most_popular_topic}</p>
            </div>
            """, unsafe_allow_html=True)
        
        st.markdown("---")
        st.subheader("📝 تاریخچه کامل تعاملات (Log)")
        
        for i, log in enumerate(reversed(st.session_state.chat_logs)):
            with st.expander(f"🕒 {log['time']} | موضوع: {log['tag']} | سوال: {log['question'][:30]}..."):
                st.write("**سوال:**", log["question"])
                st.write("**پاسخ:**", log["answer"])
