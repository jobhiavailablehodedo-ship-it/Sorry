"""
Sorry-for-you: an interactive apology website in Python (Streamlit).

Run locally:
    pip install "streamlit>=1.35"
    streamlit run sorry_app.py

Personal link (name goes in the URL, no code change needed):
    http://localhost:8501/?to=Riya&from=Yuvraj

See the replies yourself (set ADMIN_PIN env var, default 1234):
    http://localhost:8501/?to=Riya&from=Yuvraj&admin=1234
"""
import csv
import os
import random
import time
from datetime import date, datetime, time as dtime

import streamlit as st

st.set_page_config(page_title="Ek chhota sa sorry 💌", page_icon="💌", initial_sidebar_state="collapsed")
ss = st.session_state

TO = st.query_params.get("to", "meri jaan")
FROM = st.query_params.get("from", "Tumhara apna")
ADMIN_PIN = os.environ.get("ADMIN_PIN", "1234")
REPLIES = "replies.csv"

MESSAGE = (
    "Mujhe pata hai main hi hu jo tumhe baar baar pareshan kar deta hu, aur dosto ki wajah se "
    "tumhe time nahi de paata. Tum bahut khoobsurat ho, dil ki bahut saaf ho, aur mere dil ke "
    "sabse paas ho. Aage se main tumhe pura time dunga. Ek mauka do na, please? 🥺"
)
COMPLIMENTS = [
    "Tum bahut khoobsurat ho, andar se bhi aur bahar se bhi ✨",
    "Tumhara dil itna saaf hai ki sab kuch saaf dikhne lagta hai 💎",
    "Tum mere dil ke sabse paas ho 💖",
    "Tumhari smile mera favourite scene hai 😊",
    "Tumhare jaisa koi nahi hai 🌸",
]
PLANS = ["🍦 Ice cream date", "🎬 Movie night", "🍕 Pizza treat", "🚗 Long drive",
         "🫂 Tight hug", "🎁 Surprise gift", "🌅 Sunset walk"]
QUIZ = [  # (question, options, correct index or None if every option is right, ok msg, wrong msg)
    ("Tumhari muskurahat dekh kar mujhe kaisa lagta hai?",
     ["Din ban jaata hai ☀️", "Dil khush ho jaata hai 💖", "Sab tension bhool jaata hu 😌"],
     None, "Bilkul sahi, teeno hi sach hain 🥰", ""),
    ("Tumhare saath time bitana mujhe kaisa lagta hai?",
     ["Sukoon wala 🌙", "Bahut khaas ✨", "Kabhi kam nahi padta ⏳"],
     None, "Sahi! Aur main ab ise aur badhaunga 💞", ""),
    ("Aage se main tumhe kitna time dunga?",
     ["Roz thoda 🌅", "Jab tum chaho 🤗", "Pura time, dil se ⏰"],
     2, "Yes! Pura time, dil se 💞", "Thoda kam bola 😜 Sahi jawab: pura time, dil se 💞"),
    ("Tumhare dil ke baare me meri sabse badi baat?",
     ["Bahut saaf aur sachcha 💎", "Bahut pyaara 🌸", "Bahut khoobsurat 🌷"],
     None, "Sahi! Teeno sach hain 😍", ""),
    ("Ek mauka mila toh main kya karunga?",
     ["Tumhe hasaunga 😄", "Tumhara khayal rakhunga 🫶", "Dono, hamesha 💞"],
     2, "Sahi pakde hain! Dono, hamesha 💞", "Ek se kaam nahi chalega 😜 Sahi jawab: dono, hamesha 💞"),
]
MILESTONES = {10: "Dil se bol raha hu 🥺", 25: "Ab toh maaf kar do na 🥹",
              50: "50 baar! Meri ungli thak gayi 😭", 100: "Century! 🏏 Ab maaf karna hi padega"}
MOODS = [("😡", "Abhi bahut gussa hai... sahi baat hai."), ("😠", "Thoda toh sunlo mujhe 🥺"),
         ("😒", "Chalo, gussa kam ho raha hai..."), ("😕", "Ek chhoti si smile aayi kya? 👀"),
         ("🙂", "Haan! Ab thoda better lag raha hai"), ("😊", "Aww, tum muskura rahe ho"),
         ("🥰", "Mera favourite insaan wapas aa gaya")]
NO_TEXT = ["Nahi 😤", "Pakka nahi? 🙄", "Sach me? 🥺", "Ek baar aur soch lo", "Please na 🥹",
           "Theek hai, maaf kiya 😅"]

# ---------- look and feel ----------
hearts = "".join(
    f"<span class='fh' style='left:{random.randint(2, 94)}%;animation-delay:{i * 1.1:.1f}s'>"
    f"{random.choice(['💖', '💗', '🌹', '✨', '🧸'])}</span>" for i in range(9))
st.markdown(f"""
<style>
.stApp {{ background: linear-gradient(180deg,#3b2a6b,#ff8fa3); }}
.stApp h1,.stApp h2,.stApp h3,.stApp p,.stApp li,.stApp label,.stApp [data-testid="stMetricValue"],
.stApp [data-testid="stMetricLabel"] {{ color:#fff !important; }}
.stButton>button,.stDownloadButton>button {{ border-radius:14px; font-weight:700; }}
.big {{ font-size:96px; text-align:center; animation:beat 1.6s ease-in-out infinite; }}
@keyframes beat {{ 50% {{ transform:scale(1.12); }} }}
.fh {{ position:fixed; bottom:-40px; font-size:26px; opacity:.55; pointer-events:none; z-index:0;
      animation:rise 9s linear infinite; }}
@keyframes rise {{ to {{ transform:translateY(-115vh) rotate(40deg); }} }}
@media (prefers-reduced-motion:reduce) {{ .big,.fh {{ animation:none; }} }}
</style>{hearts}""", unsafe_allow_html=True)


def typewriter(text):
    for word in text.split(" "):
        yield word + " "
        time.sleep(0.05)


def save_reply(text):
    new = not os.path.exists(REPLIES)
    with open(REPLIES, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["time", "reply"])
        w.writerow([datetime.now().isoformat(timespec="seconds"), text])


# ---------- game logic (callbacks) ----------
def new_memory():
    cards = ["💖", "🧸", "🌹", "🍫", "🫂", "🎂"] * 2
    random.shuffle(cards)
    ss.mem = {"cards": cards, "open": [], "done": set(), "moves": 0}


def flip(i):
    m = ss.mem
    if len(m["open"]) == 2:
        m["open"] = []
    if i in m["open"] or i in m["done"]:
        return
    m["open"].append(i)
    if len(m["open"]) == 2:
        m["moves"] += 1
        a, b = m["open"]
        if m["cards"][a] == m["cards"][b]:
            m["done"] |= {a, b}
            m["open"] = []


def new_box():
    ss.box, ss.pick = random.randint(0, 2), None


def pick_box(i):
    ss.pick = i


def add_sorry():
    ss.sorry += 1
    if ss.sorry in MILESTONES:
        st.toast(MILESTONES[ss.sorry], icon="💖")
    if ss.sorry == 100:
        ss.party = True


def next_q():
    ss.qi += 1
    ss.checked = None


def restart_quiz():
    ss.qi, ss.score, ss.checked = 0, 0, None


for key, val in {"sorry": 0, "face": 0, "typed": False, "qi": 0, "score": 0, "checked": None,
                 "dodge": 0, "forgiven": False, "party": False, "spin": None}.items():
    ss.setdefault(key, val)
if "mem" not in ss:
    new_memory()
if "box" not in ss:
    new_box()

# ---------- hero ----------
FACES = ["🥺", "😢", "🥹", "🙈"]
st.markdown(f"<div class='big'>{FACES[ss.face]}</div>", unsafe_allow_html=True)
st.markdown(f"<h1 style='text-align:center'>Sorry, {TO}</h1>", unsafe_allow_html=True)
if not ss.typed:
    st.write_stream(typewriter(MESSAGE))
    ss.typed = True
else:
    st.write(MESSAGE)
if st.button("Tap me 🥺", use_container_width=True):
    ss.face = (ss.face + 1) % len(FACES)
    st.rerun()
if ss.party:
    st.balloons()
    ss.party = False

tabs = st.tabs(["💌 Sorry", "🎮 Games", "🧠 Quiz", "🎁 Surprises", "📸 Us", "💬 Reply"])

# ---------- tab 1: sorry ----------
with tabs[0]:
    st.subheader("Tumhara gussa meter 🌡️")
    v = st.slider("Slider ko dheere dheere sarkao", 0, 100, 0)
    face, line = MOODS[min(6, v // 15)]
    st.markdown(f"<div class='big' style='font-size:64px'>{face}</div>", unsafe_allow_html=True)
    st.write(line)
    if v == 100:
        st.balloons()

    st.subheader("Mere 3 promises 🤝")
    for title, text in [("Promise 1 ⏰", "Roz tumhare liye pakka time nikalunga, pura dhyan sirf tum par."),
                        ("Promise 2 👂", "Tumhari baat dhyan se sununga, bina beech me roke."),
                        ("Promise 3 😄", "Tumhe pareshan nahi karunga, bas hasaunga.")]:
        with st.expander(title):
            st.write(text)

    st.subheader("Sorry counter 💬")
    st.button("Sorry 💖", on_click=add_sorry, use_container_width=True)
    st.metric("Sorries said", ss.sorry)

# ---------- tab 2: games ----------
with tabs[1]:
    st.subheader("Jodi milao 🃏")
    m = ss.mem
    for row in range(3):
        cols = st.columns(4)
        for c in range(4):
            i = row * 4 + c
            shown = i in m["open"] or i in m["done"]
            cols[c].button(m["cards"][i] if shown else "❔", key=f"card{i}", on_click=flip, args=(i,),
                           disabled=i in m["done"], use_container_width=True)
    st.caption(f"Moves: {m['moves']}")
    if len(m["done"]) == 12:
        st.success(f"Jodi mil gayi in {m['moves']} moves 💞")
        st.balloons()
    st.button("Naya game 🔁", on_click=new_memory)

    st.divider()
    st.subheader("Dil kahan hai? 🎁")
    cols = st.columns(3)
    for i in range(3):
        label = "🎁" if ss.pick is None else ("💖" if i == ss.box else "💔")
        cols[i].button(label, key=f"box{i}", on_click=pick_box, args=(i,),
                       disabled=ss.pick is not None, use_container_width=True)
    if ss.pick is not None:
        if ss.pick == ss.box:
            st.success("Mil gaya! Mera dil hamesha tumhare paas hai 💖")
        else:
            st.info("Oops! Dil toh pehle se tumhare paas hai, dusra box try karo 😜")
        st.button("Phir se khelo", on_click=new_box)

    st.divider()
    st.subheader("Kaise manau? Wheel ghumao 🎡")
    if st.button("Spin 🎡", use_container_width=True):
        with st.spinner("Ghoom raha hai..."):
            time.sleep(1.2)
        ss.spin = random.choice(PLANS)
        st.balloons()
    if ss.spin:
        st.success(f"Aaj ka plan: {ss.spin}")

    st.divider()
    st.subheader("Pyaar meter ❤️")
    if st.button("Meter check karo", use_container_width=True):
        bar = st.progress(0)
        for p in range(101):
            bar.progress(p)
            time.sleep(0.01)
        st.warning("Error: pyaar is meter se zyada nikla ♾️")

# ---------- tab 3: quiz ----------
with tabs[2]:
    st.subheader("Pyaar quiz 💘")
    if ss.qi >= len(QUIZ):
        st.markdown(f"### Score: {ss.score}/{len(QUIZ)}")
        st.write("Tum meri life ki sabse khaas ho 💞" if ss.score >= 3
                 else "Koi baat nahi, jawab toh ek hi tha: tum 💖")
        st.button("Dobara khelo 🔁", on_click=restart_quiz)
    else:
        q, opts, ans, ok_msg, bad_msg = QUIZ[ss.qi]
        st.write(f"**{ss.qi + 1}/{len(QUIZ)}** {q}")
        choice = st.radio("Pick one", opts, index=None, key=f"q{ss.qi}",
                          label_visibility="collapsed", disabled=ss.checked is not None)
        if ss.checked is None:
            if st.button("Check ✅", disabled=choice is None):
                right = ans is None or opts.index(choice) == ans
                ss.checked = (right, ok_msg if right else bad_msg)
                ss.score += int(right)
                st.rerun()
        else:
            right, msg = ss.checked
            (st.success if right else st.info)(msg)
            st.button("Agla sawaal ➡️" if ss.qi < len(QUIZ) - 1 else "Result dekho 🎉", on_click=next_q)

# ---------- tab 4: surprises ----------
with tabs[3]:
    st.subheader("Scratch card 🎁")
    if st.toggle("Scratch karo ✨"):
        st.success("Aaj ka coupon: 1 free hug + 1 ice cream treat 🍦 (hamesha valid)")

    st.subheader("Compliment machine 🌸")
    if st.button("Ek compliment do", use_container_width=True):
        st.info(random.choice(COMPLIMENTS))
        st.snow()

    st.subheader("Love letter banao ✍️")
    tone = st.selectbox("Tone", ["Sweet", "Funny", "Heartfelt"])
    extra = st.text_input("Ek line apni taraf se (optional)")
    letters = {
        "Sweet": f"Dear {TO},\nSorry for every time I made you feel unimportant. You are beautiful, "
                 f"pure-hearted and close to my heart. From now on, you get my full time.",
        "Funny": f"Dear {TO},\nOfficial notice: I messed up. Punishment: unlimited hugs, snacks and "
                 f"my phone on silent when we are together. Forgive me?",
        "Heartfelt": f"Dear {TO},\nI have been thinking about how I let you down. You deserve my time "
                     f"and attention, and I promise to give both, every day.",
    }
    letter = f"{letters[tone]}\n{extra}\n\n- {FROM}".replace("\n\n\n", "\n\n")
    st.text_area("Tumhara letter", letter, height=170)
    st.download_button("Letter download karo 💌", letter, file_name="sorry_letter.txt")

    st.subheader("Date plan ek jagah 🗓️")
    picks = st.multiselect("Kya karna hai?", PLANS)
    d = st.date_input("Kab?", min_value=date.today())
    t = st.time_input("Kitne baje?", dtime(19, 0))
    if picks:
        plan = f"Date plan for {TO}: {', '.join(picks)} on {d:%d %b %Y} at {t:%H:%M}. With full attention 💖"
        st.success(plan)
        st.download_button("Plan download karo", plan, file_name="date_plan.txt")

# ---------- tab 5: us ----------
with tabs[4]:
    st.subheader("Time promise tracker ⏳")
    hrs = st.slider("Roz kitne ghante main sirf tumhe dunga?", 1, 8, 2)
    st.metric("Ek hafte me", f"{hrs * 7} ghante 💞")
    st.progress(min(hrs / 8, 1.0))

    st.subheader("Memory wall 📸")
    files = st.file_uploader("Apni photos daalo", type=["png", "jpg", "jpeg", "webp"],
                             accept_multiple_files=True)
    if files:
        cols = st.columns(2)
        for n, f in enumerate(files):
            with cols[n % 2]:
                st.image(f, use_container_width=True)
                st.text_input("Caption", key=f"cap{n}", placeholder="Ye din yaad hai? 🥰")

# ---------- tab 6: reply ----------
with tabs[5]:
    st.subheader("Ek mauka milega? 🥺")
    c1, c2 = st.columns(2)
    yes = c1.button("Maaf kiya 💖", type="primary", use_container_width=True)
    no = c2.button(NO_TEXT[ss.dodge], use_container_width=True)
    if no and ss.dodge < 5:
        ss.dodge += 1
        st.rerun()
    if (yes or no) and not ss.forgiven:
        ss.forgiven = True
        save_reply("Maaf kiya 💖")
    if ss.forgiven:
        st.balloons()
        st.snow()
        st.success("Thank you! Tumne mujhe maaf kar diya, mera din ban gaya 🥰")

    note = st.text_area("Kuch kehna hai? (optional)", placeholder="Apna reply yahan likho...")
    if st.button("Reply bhejo 💌") and note.strip():
        save_reply(note.strip())
        st.toast("Reply bhej diya 💌")

    if st.query_params.get("admin") == ADMIN_PIN and os.path.exists(REPLIES):
        st.divider()
        st.caption("Sender only: saved replies")
        with open(REPLIES, encoding="utf-8") as f:
            st.table(list(csv.DictReader(f)))
