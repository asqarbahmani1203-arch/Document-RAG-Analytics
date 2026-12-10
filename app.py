import streamlit as st
import pandas as pd
from datetime import datetime
from google import genai
from google.genai import types

st.set_page_config(
    page_title="راهکار فردا | سیستم مشاوره هوشمند اسناد و تحلیل سازمانی",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded"
)

# استایل اختصاصی
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Vazirmatn:wght@300;400;600;700;800&display=swap');
    * { font-family: 'Vazirmatn', sans-serif !important; direction: rtl; }
    .stApp { background: radial-gradient(circle at top right, #0f172a, #020617 80%); }
    .hero-box {
        background: rgba(255, 255, 255, 0.04);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 18px;
        padding: 1.8rem 2rem;
        margin-bottom: 1.5rem;
        backdrop-filter: blur(12px);
    }
    .badge-tag {
        display: inline-block;
        padding: 4px 12px;
        font-size: 0.8rem;
        font-weight: 600;
        background: rgba(59, 130, 246, 0.15);
        border: 1px solid rgba(59, 130, 246, 0.4);
        border-radius: 20px;
        color: #93c5fd;
        margin-bottom: 0.6rem;
    }
    .chat-bubble-user {
        background: rgba(59, 130, 246, 0.15);
        border: 1px solid rgba(59, 130, 246, 0.3);
        padding: 1rem 1.2rem;
        border-radius: 12px 12px 2px 12px;
        margin-bottom: 0.8rem;
        color: #e2e8f0;
    }
    .chat-bubble-agent {
        background: rgba(255, 255, 255, 0.05);
        border: 1px solid rgba(255, 255, 255, 0.1);
        padding: 1rem 1.2rem;
        border-radius: 12px 12px 12px 2px;
        margin-bottom: 0.8rem;
        color: #f8fafc;
    }
</style>
""", unsafe_allow_html=True)

# مدیریت نشست (Session State) برای پیام‌ها و داده‌های تحلیلی مدیر
if "messages" not in st.session_state:
    st.session_state.messages = []
if "query_logs" not in st.session_state:
    st.session_state.query_logs = []

GAPGPTMASKTOKEN57kxyuteqmX0X = st.secrets.get("GEMINI_API_KEY", "")

# سایدبار
with st.sidebar:
    st.markdown("### 🏢 راهکار فردا")
    st.caption("سیستم سازمانی هوش مصنوعی پاسخ به سوالات")
    st.markdown("---")
    
    st.markdown("#### 📂 بارگذاری سند مرجع")
    doc_file = st.file_uploader("فایل متنی یا سند مرجع را انتخاب کنید (TXT, MD)", type=["txt", "md"])
    
    default_sample_doc = """
فصل ۱: راهنمای گارانتی و خدمات پس از فروش
کلیه محصولات به مدت ۱۸ ماه از تاریخ فاکتور مشمول گارانتی تعویض قطعات می‌باشند. نوسانات برق و آب‌خوردگی شامل گارانتی نمی‌شود. برای فعال‌سازی گارانتی، شماره سریال را به سامانه پیامک کنید.

فصل ۲: شرایط مرجوعی و انصراف از خرید
مشتری تا ۷ روز پس از دریافت کالا در صورتی که پلمپ باز نشده باشد می‌تواند کالا را مرجوع کند. هزینه بازگشت بر عهده مشتری است مگر اینکه کالا معیوب به دست او رسیده باشد.

فصل ۳: قیمت‌گذاری، تخفیف‌های تجاری و موجودی
سفارش‌های بیش از ۵۰ میلیون تومان مشمول ۱۰ درصد تخفیف همکاری و ارسال رایگان درون شهری می‌شوند. برای صدور فاکتور رسمی، ارائه گواهی ارزش افزوده الزامی است.

فصل ۴: زمان‌بندی ارسال و پیگیری سفارش‌ها
ارسال در تهران ظرف ۲۴ ساعت کاری با پیک و برای شهرستان‌ها ظرف ۴۸ تا ۷۲ ساعت با پست پیشتاز یا تیپاکس انجام می‌پذیرد. کد رهگیری پس از تحویل پیامک می‌گردد.
"""
    if doc_file is not None:
        knowledge_base = doc_file.read().decode("utf-8")
        st.success("✅ سند اختصاصی بارگذاری شد.")
    else:
        knowledge_base = default_sample_doc
        st.info("ℹ️ در حال حاضر از «سند پیش‌فرض سازمانی» استفاده می‌شود.")

# تب‌های برنامه: بخش مشتری و بخش مدیریت
tab_client, tab_admin = st.tabs(["💬 پنجره گفتگوی مشتری (Client Facing)", "📊 داشبورد تحلیل و مانیتورینگ مدیر"])

# ----------------------------------------------------
# تب اول: تعامل مشتری با دستیار هوشمند
# ----------------------------------------------------
with tab_client:
    st.markdown("""
    <div class="hero-box">
        <div class="badge-tag">Knowledge Engine v1.0</div>
        <h2 style="color: white; margin-top: 0;">سامانه پاسخگویی هوشمند به اسناد و کاتالوگ‌ها</h2>
        <p style="color: #94a3b8; margin-bottom: 0;">پاسخ دقیق مستخرج از آیین‌نامه‌ها، اسناد فنی یا موجودی به همراه ارجاع صریح به فصل و بخش مرجع.</p>
    </div>
    """, unsafe_allow_html=True)

    # نمایش تاریخچه گفتگو
    for msg in st.session_state.messages:
        if msg["role"] == "user":
            st.markdown(f'<div class="chat-bubble-user">👤 <b>شما:</b> {msg["content"]}</div>', unsafe_allow_html=True)
        else:
            st.markdown(f'<div class="chat-bubble-agent">🤖 <b>دستیار هوشمند:</b><br>{msg["content"]}</div>', unsafe_allow_html=True)

    user_query = st.chat_input("سوال خود را از راهنما بپرسید (مثال: شرایط گارانتی چطوریه؟ یا چقدر طول میکشه ارسال بشه؟)...")

    if user_query:
        if not GAPGPTMASKTOKEN57kxyuteqmX1X:
            st.error("کلید GEMINI_API_KEY در تنظیمات Secrets ثبت نشده است.")
            st.stop()

        st.session_state.messages.append({"role": "user", "content": user_query})
        st.markdown(f'<div class="chat-bubble-user">👤 <b>شما:</b> {user_query}</div>', unsafe_allow_html=True)

        with st.spinner("🔍 در حال جستجو در اسناد و استخراج ارجاعات..."):
            try:
                client = genai.Client(GAPGPTMASKTOKEN57kxyuteqmX2X=GAPGPTMASKTOKEN57kxyuteqmX3X)
                
                system_prompt = f"""
                تو نماینده پاسخگوی شرکت هستی. تنها منبع معتبر تو سند زیر است:
                ====================
                {knowledge_base}
                ====================
                
                قوانین بسیار مهم:
                ۱. فقط بر اساس سند بالا جواب بده. اگر پاسخ در سند نیست صریحاً بگو «این موضوع در راهنما ذکر نشده و باید با کارشناس تماس بگیرید». از خودت چیزی اضافه نکن.
                ۲. حتماً در پایان جوابت، بخشی تحت عنوان:
                «📌 منبع استخراج: [نام بخش یا فصل دقیق مرجع]» قرار بده.
                ۳. در خط آخر حتماً یک خط به شکل زیر با کلمه کلیدی بخش مرتبط چاپ کن تا سیستم مانیتورینگ متوجه شود کدام بخش پرکاربرد بوده:
                TAG: [فصل یا موضوع]
                """
                
                response = client.models.generate_content(
                    model='gemini-3.5-flash-lite',
                    contents=[system_prompt, f"سوال مشتری: {user_query}"]
                )
                
                resp_text = response.text
                
                # استخراج تگ مانیتورینگ برای پنل مدیر
                detected_section = "عمومی / سایر"
                clean_response = resp_text
                if "TAG:" in resp_text:
                    parts = resp_text.split("TAG:")
                    clean_response = parts[0].strip()
                    detected_section = parts[1].strip()

                st.session_state.messages.append({"role": "agent", "content": clean_response})
                st.markdown(f'<div class="chat-bubble-agent">🤖 <b>دستیار هوشمند:</b><br>{clean_response}</div>', unsafe_allow_html=True)
                
                # ذخیره لاگ تعامل برای مدیر
                st.session_state.query_logs.append({
                    "زمان": datetime.now().strftime("%H:%M:%S"),
                    "پرسش مشتری": user_query,
                    "بخش ارجاعی سند": detected_section
                })
                
            except Exception as e:
                st.error(f"خطا در ارتباط با مدل: {str(e)}")

# ----------------------------------------------------
# تب دوم: داشبورد اختصاصی مدیر (تحلیل بازخوردها و پرمخاطب‌ترین بخش‌ها)
# ----------------------------------------------------
with tab_admin:
    st.markdown("### 📊 تحلیل هوشمند تعاملات مشتریان و ترافیک اسناد")
    st.caption("مدیر کسب‌وکار می‌تواند در این بخش ارزیابی کند که مشتریان بیشتر روی کدام بخش‌های سند ابهام دارند تا فرآیندها یا محصولات را بهبود دهد.")
    
    if len(st.session_state.query_logs) == 0:
        st.info("هنوز داده‌ای ثبت نشده است. از تب گفتگوی مشتری چند سوال بپرسید تا آمار شکل بگیرد.")
    else:
        df_logs = pd.DataFrame(st.session_state.query_logs)
        
        m1, m2 = st.columns(2)
        with m1:
            st.metric("تعداد کل پرسش‌های ثبت شده", len(df_logs))
        with m2:
            top_topic = df_logs["بخش ارجاعی سند"].mode()[0] if not df_logs.empty else "-"
            st.metric("پرمخاطب‌ترین موضوع / بخش", top_topic)
            
        st.markdown("#### توزیع پرسش‌ها بر اساس بخش‌های سند مرجع:")
        topic_counts = df_logs["بخش ارجاعی سند"].value_counts()
        st.bar_chart(topic_counts)
        
        st.markdown("#### جزئیات لاگ‌های پرس‌وجو:")
        st.dataframe(df_logs, use_container_width=True)
