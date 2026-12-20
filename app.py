
import streamlit as st
import sqlite3
import hashlib
from datetime import datetime
import smtplib
from email.message import EmailMessage

DB_NAME = "sharecircle.db"

st.set_page_config(page_title="ShareCircle", page_icon="🔵", layout="wide", initial_sidebar_state="expanded")

# -------------------- DATABASE --------------------
def db():
    return sqlite3.connect(DB_NAME, check_same_thread=False)

def hash_password(password):
    return hashlib.sha256(password.encode("utf-8")).hexdigest()

def init_db():
    with db() as con:
        cur = con.cursor()
        cur.execute("""CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL, email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL, role TEXT NOT NULL DEFAULT 'user',
            joined_at TEXT NOT NULL)""")
        cur.execute("""CREATE TABLE IF NOT EXISTS resources(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            owner_id INTEGER NOT NULL, title TEXT NOT NULL,
            category TEXT NOT NULL, description TEXT,
            condition_text TEXT, location TEXT, share_type TEXT NOT NULL,
            image_url TEXT, status TEXT NOT NULL DEFAULT 'Available',
            created_at TEXT NOT NULL,
            FOREIGN KEY(owner_id) REFERENCES users(id))""")
        cur.execute("""CREATE TABLE IF NOT EXISTS borrow_requests(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            resource_id INTEGER NOT NULL, requester_id INTEGER NOT NULL,
            owner_id INTEGER NOT NULL, message TEXT,
            status TEXT NOT NULL DEFAULT 'Pending',
            created_at TEXT NOT NULL,
            FOREIGN KEY(resource_id) REFERENCES resources(id))""")
        cur.execute("""CREATE TABLE IF NOT EXISTS notifications(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL, message TEXT NOT NULL,
            is_read INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL)""")

        admin = cur.execute(
            "SELECT id FROM users WHERE email=?",
            ("admin@sharecircle.com",)
        ).fetchone()

        if not admin:
            cur.execute("""INSERT INTO users(name,email,password,role,joined_at)
                           VALUES(?,?,?,?,?)""",
                        ("ShareCircle Admin", "admin@sharecircle.com",
                         hash_password("Admin@123"), "admin",
                         datetime.now().isoformat(timespec="seconds")))
        con.commit()


def query(sql, params=(), one=False):
    with db() as con:
        cur = con.cursor()
        cur.execute(sql, params)
        rows = cur.fetchall()
        con.commit()
    return rows[0] if one and rows else (None if one else rows)

def execute(sql, params=()):
    with db() as con:
        cur = con.cursor()
        cur.execute(sql, params)
        con.commit()
        return cur.lastrowid

def reset_password(email, new_password):
    user = query(
        "SELECT id FROM users WHERE lower(email)=lower(?)",
        (email.strip(),),
        one=True
    )

    if user:
        execute(
            "UPDATE users SET password=? WHERE id=?",
            (hash_password(new_password), user[0])
        )
        return True

    return False

def notify(user_id, message):
    execute("INSERT INTO notifications(user_id,message,created_at) VALUES(?,?,?)",
            (user_id, message, datetime.now().isoformat(timespec="seconds")))

init_db()

def send_email(to_email, subject, body, reply_to=None):
    try:
        sender = st.secrets["email"]["sender"]
        app_password = st.secrets["email"]["password"].replace(" ", "")

        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = sender
        msg["To"] = to_email

        if reply_to:
            msg["Reply-To"] = reply_to

        msg.set_content(body)

        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=20) as server:
            server.login(sender, app_password)
            server.send_message(msg)

        return True

    except Exception as e:
        st.warning(f"Email could not be sent: {e}")
        return False

# -------------------- DESIGN --------------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Manrope:wght@500;600;700;800&display=swap');
html, body, [class*="css"] {font-family:'DM Sans',sans-serif;}
.stApp {background:#F6F8FC;color:#172033;}
[data-testid="stHeader"] {background:transparent;}
.block-container {padding-top:1.7rem;padding-bottom:2.5rem;max-width:1450px;}
h1,h2,h3 {font-family:'Manrope',sans-serif;color:#18243A;}

/* ORIGINAL LOGIN PAGE: preserve the blue two-column look */
.login-heading {color:#2866B8;font-size:17px;font-weight:800;letter-spacing:1px;}
.login-subtitle {color:#77839A;font-size:13px;margin-bottom:15px;}
div[data-testid="stVerticalBlockBorderWrapper"] {border-radius:20px;border-color:#E5EAF3;}
div.stButton > button {border-radius:10px;font-weight:700;border:1px solid #DCE5F2;}
div.stButton > button[kind="primary"] {background:#2866B8;border-color:#2866B8;color:white;}
.stTextInput input,.stTextArea textarea,.stSelectbox div[data-baseweb="select"] {border-radius:10px;}
hr {border-color:#E9EDF5;}

/* AUTHENTICATED APP: lavender and royal-purple theme */
.stApp:has([data-testid="stSidebar"]) {background:#F7F5FF;color:#25213A;}
.stApp:has([data-testid="stSidebar"]) [data-testid="stHeader"] {background:rgba(247,245,255,0);}
.stApp:has([data-testid="stSidebar"]) [data-testid="stSidebar"] {background:#F0EBFF;border-right:1px solid #E5DDFB;}
.stApp:has([data-testid="stSidebar"]) [data-testid="stSidebar"] * {color:#35265C;}
.stApp:has([data-testid="stSidebar"]) h1,
.stApp:has([data-testid="stSidebar"]) h2,
.stApp:has([data-testid="stSidebar"]) h3 {font-family:'Manrope',sans-serif;color:#292044;}
.stApp:has([data-testid="stSidebar"]) .hero {
 background:linear-gradient(115deg,#4D2B91 0%,#704BC1 58%,#9676DF 100%);
 padding:30px 34px;border-radius:22px;color:white;margin-bottom:22px;
 box-shadow:0 12px 30px rgba(91,58,160,.15);
}
.stApp:has([data-testid="stSidebar"]) .hero h1 {color:white;font-size:32px;margin:0 0 7px 0;}
.stApp:has([data-testid="stSidebar"]) .hero p {color:#F0E9FF;font-size:15px;margin:0;}
.stApp:has([data-testid="stSidebar"]) .eyebrow {font-size:11px;letter-spacing:2px;font-weight:800;color:#E3D6FF;text-transform:uppercase;}
.stApp:has([data-testid="stSidebar"]) .metric {
 background:#FFFFFF;border:1px solid #E9E2F8;border-radius:17px;padding:19px 20px;
 box-shadow:0 5px 18px rgba(68,45,112,.045);min-height:112px;
}
.stApp:has([data-testid="stSidebar"]) .metric-label {color:#817895;font-size:13px;font-weight:600;}
.stApp:has([data-testid="stSidebar"]) .metric-value {color:#35245F;font-family:'Manrope';font-size:29px;font-weight:800;margin-top:5px;}
.stApp:has([data-testid="stSidebar"]) .metric-note {color:#478B72;font-size:12px;margin-top:2px;}
.stApp:has([data-testid="stSidebar"]) .resource-card {
 background:white;border:1px solid #E9E2F8;border-radius:17px;padding:17px;margin-bottom:12px;min-height:180px;
}
.stApp:has([data-testid="stSidebar"]) .pill {display:inline-block;background:#EEE7FC;color:#6845B3;border-radius:30px;padding:5px 10px;font-size:11px;font-weight:700;}
.stApp:has([data-testid="stSidebar"]) .muted {color:#827A94;font-size:13px;}
.stApp:has([data-testid="stSidebar"]) .section-note {color:#827A94;font-size:14px;margin-top:-8px;margin-bottom:18px;}
.stApp:has([data-testid="stSidebar"]) div.stButton > button {border-radius:12px;font-weight:700;border:1px solid #DDD2F5;}
.stApp:has([data-testid="stSidebar"]) div.stButton > button[kind="primary"] {background:#8054D6;border-color:#8054D6;color:white;}
.stApp:has([data-testid="stSidebar"]) div.stButton > button[kind="primary"]:hover {background:#6840B8;border-color:#6840B8;color:white;}
.stApp:has([data-testid="stSidebar"]) [data-testid="stSidebar"] [role="radiogroup"] label {border-radius:10px;padding:7px 10px;}
.stApp:has([data-testid="stSidebar"]) [data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {background:#E4D9FA;color:#603DAA;font-weight:700;}
.stApp:has([data-testid="stSidebar"]) hr {border-color:#E8E0F7;}
</style>
""", unsafe_allow_html=True)


# -------------------- HELPERS --------------------
def money_free_text(value):
    return value if value else "Community share"

def logout():
    for key in ["user_id", "user_name", "user_role", "user_email"]:
        st.session_state.pop(key, None)
    st.rerun()


# -------------------- LOGIN SCREEN --------------------
def login_screen():

    if "show_forgot" not in st.session_state:
        st.session_state.show_forgot = False

    st.write("")
    st.write("")

    left, right = st.columns([1.15, 0.85], gap="large")

    # LEFT SIDE - BRANDING
    with left:
        st.markdown("""
        <div style="
            background: linear-gradient(140deg,#173B75,#2866B8,#829FEA);
            padding: 55px 38px;
            border-radius: 24px;
            min-height: 520px;
            color: white;
        ">
            <h2 style="color:white;">🔵 ShareCircle</h2>
            <p style="color:#D7E5FF;">COMMUNITY RESOURCE NETWORK</p>
            <h1 style="color:white;">Good things are better when shared.</h1>
            <p style="color:white;">
                A community where people share useful resources,
                help each other and make everyday life easier.
            </p>
            <p style="color:white;">📚 Share books, electronics and useful items</p>
            <p style="color:white;">🤝 Connect with people in your community</p>
            <p style="color:white;">🌱 Reduce waste and make sharing meaningful</p>
        </div>
        """, unsafe_allow_html=True)

    # RIGHT SIDE - AUTHENTICATION
    with right:
        with st.container(border=True):

            st.markdown(
                '<div class="login-heading">WELCOME TO SHARECIRCLE</div>',
                unsafe_allow_html=True
            )

            st.title("Welcome back!")

            st.markdown(
                '<div class="login-subtitle">Sign in to continue your sharing journey.</div>',
                unsafe_allow_html=True
            )

            tab_login, tab_signup = st.tabs(["Log in", "Create account"])

            # ---------------- LOGIN TAB ----------------
            with tab_login:

                email = st.text_input(
                    "Email address",
                    key="login_email"
                )

                password = st.text_input(
                    "Password",
                    type="password",
                    key="login_password"
                )

                if st.button("Forgot Password?", key="forgot_password_btn"):
                    st.session_state.show_forgot = not st.session_state.show_forgot

                # RESET PASSWORD FORM
                if st.session_state.show_forgot:

                    st.subheader("Reset Password")

                    reset_email_value = st.text_input(
                        "Registered Email",
                        key="reset_email"
                    )

                    reset_new_password = st.text_input(
                        "New Password",
                        type="password",
                        key="reset_new_password"
                    )

                    reset_confirm_password = st.text_input(
                        "Confirm Password",
                        type="password",
                        key="reset_confirm_password"
                    )

                    if st.button(
                        "Reset Password",
                        key="reset_password_btn",
                        use_container_width=True
                    ):

                        if not reset_email_value.strip():
                            st.error("Enter your registered email.")

                        elif not reset_new_password or not reset_confirm_password:
                            st.error("Please fill all password fields.")

                        elif reset_new_password != reset_confirm_password:
                            st.error("Passwords do not match.")

                        elif len(reset_new_password) < 6:
                            st.error("Password must contain at least 6 characters.")

                        elif reset_password(reset_email_value, reset_new_password):
                            st.success("Password reset successfully!")
                            st.session_state.show_forgot = False

                        else:
                            st.error("Email not registered.")

                # LOGIN BUTTON
                if st.button(
                    "Log in →",
                    type="primary",
                    use_container_width=True,
                    key="login_submit_btn"
                ):

                    user = query(
                        "SELECT id,name,email,password,role FROM users WHERE lower(email)=lower(?)",
                        (email.strip(),),
                        one=True
                    )

                    if user and user[3] == hash_password(password):

                        st.session_state.user_id = user[0]
                        st.session_state.user_name = user[1]
                        st.session_state.user_email = user[2]
                        st.session_state.user_role = user[4]
                        st.session_state.login_success = True
                        welcome_exists = query(
                        "SELECT id FROM notifications WHERE user_id=? AND message=?",
                         (user[0], "Welcome to ShareCircle! We are happy to have you in our community."),
                          one=True
                          )

                        if not welcome_exists:
                         notify(
                         user[0],
                        "Welcome to ShareCircle! We are happy to have you in our community."
                           )
                      

                        st.rerun()

                    else:
                        st.error("Invalid email or password.")

          
           
            with tab_signup:

                name = st.text_input("Full name", key="signup_name")
                new_email = st.text_input("Email address", key="signup_email")
                new_password = st.text_input(
                    "Create password", type="password", key="signup_password"
                )
                confirm = st.text_input(
                    "Confirm password", type="password", key="signup_confirm"
                )

                if st.button(
                    "Create account →",
                    type="primary",
                    use_container_width=True,
                    key="signup_submit_btn"
                ):

                    if not name.strip() or not new_email.strip() or not new_password:
                        st.error("Please fill in all fields.")

                    elif "@" not in new_email or "." not in new_email:
                        st.error("Enter a valid email address.")

                    elif len(new_password) < 6:
                        st.error("Password must contain at least 6 characters.")

                    elif new_password != confirm:
                        st.error("Passwords do not match.")

                    else:
                        try:
                            uid = execute(
                                """INSERT INTO users(name,email,password,role,joined_at)
                                VALUES(?,?,?,?,?)""",
                                (
                                    name.strip(),
                                    new_email.strip().lower(),
                                    hash_password(new_password),
                                    "user",
                                    datetime.now().isoformat(timespec="seconds")
                                )
                            )

                            st.success(
                                "Account created successfully! Welcome to ShareCircle!"
                            )

                            notify(
                                uid,
                                "Welcome to ShareCircle! We are happy to have you in our community."
                            )

                            email_sent = send_email(
                                new_email.strip().lower(),
                                "Welcome to ShareCircle!",
                                f"""Hi {name.strip()},

Welcome to ShareCircle!

Your account has been created successfully.
Start sharing resources and helping your community.

Thank you,
ShareCircle Team"""
                            )

                            if email_sent:
                                st.success(
                                    "Welcome email sent successfully! Please check your inbox."
                                )
                            else:
                                st.error(
                                    "Account created, but welcome email could not be sent."
                                )

                            st.session_state.show_forgot = False

                        except sqlite3.IntegrityError:
                            st.error("This email is already registered.")

                st.write("")

                st.markdown(
                    "<center style='color:#8994A8;font-size:12px;'>"
                    "ShareCircle · Share more. Waste less. 🌱"
                    "</center>",
                    unsafe_allow_html=True
                )



# -------------------- DASHBOARD HELPERS --------------------
def metric_card(label, value, note=""):
    st.markdown(f"""<div class="metric"><div class="metric-label">{label}</div>
    <div class="metric-value">{value}</div><div class="metric-note">{note}</div></div>""",
                unsafe_allow_html=True)


def resource_image(url):
    if url and url.startswith(("https://", "http://")):
        try:
            import requests
            from PIL import Image
            from io import BytesIO

            response = requests.get(
                url,
                headers={"User-Agent": "Mozilla/5.0"},
                timeout=15
            )
            response.raise_for_status()

            img = Image.open(BytesIO(response.content))
            st.image(img, use_container_width=True)

        except Exception:
            st.warning("Image could not be loaded. Please use another image URL.")
    else:
        st.markdown(
            '<div style="height:125px;background:#EDF3FC;border-radius:12px;'
            'display:flex;align-items:center;justify-content:center;font-size:42px;">📦</div>',
            unsafe_allow_html=True
        )


# -------------------- SHARE RESOURCE --------------------
def add_resource_page():
    st.title("Share a resource")
    st.markdown('<div class="section-note">List something useful that someone in your community can use.</div>',
                unsafe_allow_html=True)
    with st.form("add_resource_form", clear_on_submit=True):
        title = st.text_input("Resource name *", placeholder="e.g. Cordless drill")
        c1, c2 = st.columns(2)
        category = c1.selectbox("Category", ["Books & Education","Electronics","Tools & DIY",
                                               "Sports & Outdoors","Home & Kitchen","Furniture",
                                               "Clothing","Other"])
        share_type = c2.selectbox("Sharing type", ["Borrow","Give away","Both"])
        description = st.text_area("Description", placeholder="Describe the resource and how it can be used.")
        c3, c4 = st.columns(2)
        condition_text = c3.selectbox("Condition", ["New","Like new","Good","Fair"])
        location = c4.text_input("Area / location", placeholder="e.g. Gudivada")
        image_url = st.text_input("Image URL (optional)", placeholder="https://...")
        submitted = st.form_submit_button("Publish resource", type="primary", use_container_width=True)
    if submitted:
        if not title.strip():
            st.error("Resource name is required.")
        else:
            execute("""INSERT INTO resources(owner_id,title,category,description,condition_text,location,
                        share_type,image_url,status,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)""",
                    (st.session_state.user_id,title.strip(),category,description.strip(),condition_text,
                     location.strip(),share_type,image_url.strip(),"Available",
                     datetime.now().isoformat(timespec="seconds")))
            st.success("Your resource is now listed!")
            st.rerun()


# -------------------- EXPLORE RESOURCES --------------------
def explore_page():
    st.title("Explore resources")
    st.markdown('<div class="section-note">Discover useful things shared by people around your community.</div>',
                unsafe_allow_html=True)
    c1,c2,c3 = st.columns([2,1,1])
    search = c1.text_input("Search resources", placeholder="Search by name or keyword")
    category = c2.selectbox("Category", ["All categories","Books & Education","Electronics","Tools & DIY",
                                          "Sports & Outdoors","Home & Kitchen","Furniture","Clothing","Other"])
    share_type = c3.selectbox("Sharing type", ["All","Borrow","Give away","Both"])
    sql = """SELECT r.id,r.owner_id,r.title,r.category,r.description,r.condition_text,r.location,
             r.share_type,r.image_url,r.status,u.name FROM resources r JOIN users u ON r.owner_id=u.id
             WHERE r.status='Available' AND r.owner_id != ?"""
    params = [st.session_state.user_id]
    if search.strip():
        sql += " AND (r.title LIKE ? OR r.description LIKE ?)"
        params += [f"%{search}%",f"%{search}%"]
    if category != "All categories":
        sql += " AND r.category=?"; params.append(category)
    if share_type != "All":
        sql += " AND (r.share_type=? OR r.share_type='Both')"; params.append(share_type)
    sql += " ORDER BY r.id DESC"
    items = query(sql, tuple(params))
    if not items:
        st.info("No matching resources yet. Try another filter or add a resource of your own.")
    for item in items:
        rid, owner_id, title, cat, desc, condition, loc, kind, img, status, owner = item
        with st.container(border=True):
            left,right = st.columns([1,2.2], gap="large")
            with left:
                resource_image(img)
            with right:
                st.markdown(f"### {title}")
                st.markdown(f'<span class="pill">{cat}</span> &nbsp; <span class="pill">{kind}</span>',
                            unsafe_allow_html=True)
                st.write(desc or "No description provided.")
                st.caption(f"Shared by {owner}  ·  {condition or 'Condition not specified'}  ·  {loc or 'Location not specified'}")
                with st.form(f"request_{rid}"):
                    message = st.text_input("Message to owner", placeholder="Hi, I would like to borrow this.")
                    if st.form_submit_button("Send request", type="primary"):
                        already = query("SELECT id FROM borrow_requests WHERE resource_id=? AND requester_id=? AND status IN ('Pending','Approved')",
                                        (rid,st.session_state.user_id),one=True)
                        if already:
                            st.warning("You already have an active request for this resource.")
                        else:
                            execute("""INSERT INTO borrow_requests(resource_id,requester_id,owner_id,message,status,created_at)
                                       VALUES(?,?,?,?,?,?)""",
                                    (rid,st.session_state.user_id,owner_id,message.strip(),"Pending",
                                     datetime.now().isoformat(timespec="seconds")))
                            notify(owner_id, f"{st.session_state.user_name} requested your resource: {title}")
                            owner_email = query(
                                "SELECT email FROM users WHERE id=?",
                                (owner_id,),
                                one=True
                            )
                            requester_email = query(
                            "SELECT email FROM users WHERE id=?",
                             (st.session_state.user_id,),
                              one=True
                              )
                            if owner_email and requester_email:
                             send_email(
        owner_email[0],
        "New Borrow Request - ShareCircle",
        f"""Hi,

You have received a new borrow request from
{st.session_state.user_name}.

Please log in to ShareCircle to view the request.

Thank you,
ShareCircle Team""",
        requester_email[0]
    )

                            st.success("Request sent to the owner.")
                            st.rerun()



# -------------------- BORROW REQUESTS --------------------
def requests_page():
    st.title("Borrow requests")

    incoming, outgoing = st.tabs(["Requests received", "Requests sent"])

    with incoming:
        rows = query("""
            SELECT b.id, b.message, b.status, b.created_at,
                   r.title, u.name, u.email
            FROM borrow_requests b
            JOIN resources r ON b.resource_id = r.id
            JOIN users u ON b.requester_id = u.id
            WHERE b.owner_id = ?
            ORDER BY b.id DESC
        """, (st.session_state.user_id,))

        if not rows:
            st.info("You have not received any requests yet.")

        for rid, msg, status, created, title, person, requester_email in rows:

            with st.container(border=True):
                st.markdown(f"**{title}** · Request from **{person}**")
                st.write(msg or "No message added.")
                st.caption(f"{status} · {created[:16].replace('T',' ')}")

                if status == "Pending":
                    a, b = st.columns(2)

                    # APPROVE
                    if a.button(
                        "Approve",
                        key=f"approve_{rid}",
                        type="primary",
                        use_container_width=True
                    ):
                        resource = query(
                            "SELECT resource_id FROM borrow_requests WHERE id=?",
                            (rid,),
                            one=True
                        )

                        if resource:
                            resource_id = resource[0]

                            available = query(
                                "SELECT id FROM resources WHERE id=? AND status='Available'",
                                (resource_id,),
                                one=True
                            )

                            if available:
                                execute(
                                    "UPDATE resources SET status='Borrowed' WHERE id=?",
                                    (resource_id,)
                                )

                                execute(
                                    "UPDATE borrow_requests SET status='Approved' WHERE id=?",
                                    (rid,)
                                )

                                # Reject other pending requests
                                execute(
                                    """UPDATE borrow_requests
                                       SET status='Rejected'
                                       WHERE resource_id=? AND id!=? AND status='Pending'""",
                                    (resource_id, rid)
                                )

                                send_email(
                                    requester_email,
                                    "Borrow Request Approved - ShareCircle",
                                    f"""Hi {person},

Your request for "{title}" has been approved!

Please log in to ShareCircle for more details.

ShareCircle Team"""
                                )

                                st.success("Request approved! Product is now unavailable.")
                                st.rerun()

                            else:
                                st.warning("This product is no longer available.")
                                st.rerun()

                    # REJECT
                    if b.button(
                        "Reject",
                        key=f"reject_{rid}",
                        use_container_width=True
                    ):
                        execute(
                            "UPDATE borrow_requests SET status='Rejected' WHERE id=?",
                            (rid,)
                        )

                        send_email(
                            requester_email,
                            "Borrow Request Update - ShareCircle",
                            f"""Hi {person},

Your request for "{title}" was not approved.

You can explore other available resources on ShareCircle.

ShareCircle Team"""
                        )

                        st.rerun()

                elif status == "Approved":
                    if st.button(
                        "Mark as returned",
                        key=f"returned_{rid}"
                    ):
                        resource = query(
                            "SELECT resource_id FROM borrow_requests WHERE id=?",
                            (rid,),
                            one=True
                        )

                        execute(
                            "UPDATE borrow_requests SET status='Returned' WHERE id=?",
                            (rid,)
                        )

                        if resource:
                            execute(
                                "UPDATE resources SET status='Available' WHERE id=?",
                                (resource[0],)
                            )

                        send_email(
                            requester_email,
                            "Product Returned - ShareCircle",
                            f"""Hi {person},

The resource "{title}" has been marked as returned.

Thank you for using ShareCircle!

ShareCircle Team"""
                        )

                        st.success("Product returned and available again!")
                        st.rerun()

    # OUTGOING REQUESTS
    with outgoing:
        rows = query("""
            SELECT b.id, b.message, b.status, b.created_at,
                   r.title, u.name
            FROM borrow_requests b
            JOIN resources r ON b.resource_id = r.id
            JOIN users u ON b.owner_id = u.id
            WHERE b.requester_id = ?
            ORDER BY b.id DESC
        """, (st.session_state.user_id,))

        if not rows:
            st.info("You have not sent any requests yet.")

        for rid, msg, status, created, title, owner in rows:
            with st.container(border=True):
                st.markdown(f"**{title}**")
                st.caption(
                    f"Owner: {owner} · {status} · "
                    f"{created[:16].replace('T',' ')}"
                )

                if msg:
                    st.write(msg)
   

# -------------------- MY RESOURCES --------------------
def my_resources_page():
    st.title("My shared resources")
    rows = query("""SELECT id,title,category,share_type,status,location,created_at
                    FROM resources WHERE owner_id=? ORDER BY id DESC""",(st.session_state.user_id,))
    if not rows: st.info("You haven't shared anything yet.")
    for rid,title,cat,kind,status,loc,created in rows:
        with st.container(border=True):
            a,b,c = st.columns([3,1,1])
            a.markdown(f"**{title}**")
            a.caption(f"{cat} · {kind} · {loc or 'Location not specified'}")
            b.write(status)
            if c.button("Remove",key=f"remove_resource_{rid}"):
                execute("UPDATE resources SET status='Removed' WHERE id=? AND owner_id=?",
                        (rid,st.session_state.user_id))
                st.rerun()


# -------------------- NOTIFICATIONS --------------------
def notifications_page():
    st.title("Notifications")
    rows = query("SELECT id,message,is_read,created_at FROM notifications WHERE user_id=? ORDER BY id DESC",
                 (st.session_state.user_id,))
    if not rows: st.info("You're all caught up. Notifications will appear here.")
    for nid,message,is_read,created in rows:
        with st.container(border=True):
            if message.startswith("Welcome to ShareCircle"):
             st.markdown("💜 **ShareCircle Admin**")
            else:
             st.markdown("🔔 **ShareCircle Notification**")
            st.markdown(("🔵 " if not is_read else "⚪ ") + message)
            st.caption(created[:16].replace("T"," "))
            if not is_read and st.button("Mark as read",key=f"read_{nid}"):
                execute("UPDATE notifications SET is_read=1 WHERE id=?",(nid,))
                st.rerun()


# -------------------- PROFILE --------------------
def profile_page():
    st.title("My profile")
    user = query("SELECT name,email,joined_at,role FROM users WHERE id=?",
                 (st.session_state.user_id,),one=True)
    with st.container(border=True):
        st.subheader(user[0])
        st.write(user[1])
        st.caption(f"Member since {user[2][:10]} · {user[3].title()}")
    new_name = st.text_input("Update display name",value=user[0])
    if st.button("Save profile",type="primary"):
        if new_name.strip():
            execute("UPDATE users SET name=? WHERE id=?",(new_name.strip(),st.session_state.user_id))
            st.session_state.user_name = new_name.strip()
            st.success("Profile updated.")
            st.rerun()


# -------------------- ADMIN --------------------
def admin_page():
    st.title("Administration")
    st.markdown('<div class="section-note">Monitor the community and manage shared resources.</div>',
                unsafe_allow_html=True)
    users = query("SELECT id,name,email,role,joined_at FROM users ORDER BY id DESC")
    resources = query("""SELECT r.id,r.title,r.category,r.status,u.name FROM resources r
                         JOIN users u ON r.owner_id=u.id ORDER BY r.id DESC""")
    requests = query("SELECT id,status,created_at FROM borrow_requests ORDER BY id DESC")
    a,b,c,d = st.columns(4)
    with a: metric_card("REGISTERED USERS",len(users))
    with b: metric_card("TOTAL RESOURCES",len(resources))
    with c: metric_card("BORROW REQUESTS",len(requests))
    with d: metric_card("PENDING REQUESTS",sum(1 for x in requests if x[1]=="Pending"))

    t1,t2,t3 = st.tabs(["Users","Resources","Requests"])

    with t1:
        for uid,name,email,role,joined in users:
            with st.container(border=True):
                x,y = st.columns([3,1])
                x.markdown(f"**{name}**")
                x.caption(f"{email} · {role}")
                if role != "admin" and y.button("Remove user",key=f"admin_user_{uid}"):
                    execute("DELETE FROM notifications WHERE user_id=?",(uid,))
                    execute("DELETE FROM borrow_requests WHERE requester_id=? OR owner_id=?",(uid,uid))
                    execute("DELETE FROM resources WHERE owner_id=?",(uid,))
                    execute("DELETE FROM users WHERE id=?",(uid,))
                    st.rerun()

    with t2:
        for rid,title,cat,status,owner in resources:
            with st.container(border=True):
                x,y = st.columns([3,1])
                x.markdown(f"**{title}**")
                x.caption(f"{cat} · {owner} · {status}")
                if status != "Removed" and y.button("Remove listing",key=f"admin_res_{rid}"):
                    execute("UPDATE resources SET status='Removed' WHERE id=?",(rid,))
                    st.rerun()

    with t3:
        for rid,status,created in requests:
            st.write(f"Request #{rid} · {status} · {created[:16].replace('T',' ')}")


# -------------------- APP --------------------
if "user_id" not in st.session_state:
    login_screen()
    st.stop()
    st.success(f"Welcome back, {st.session_state.user_name}! 👋")
    st.session_state.login_success = False

uid = st.session_state.user_id
role = st.session_state.user_role
unread = query("SELECT COUNT(*) FROM notifications WHERE user_id=? AND is_read=0",(uid,),one=True)[0]

with st.sidebar:
    st.markdown("## 🔵 ShareCircle")
    st.caption("Community resource sharing")
    st.divider()
    st.markdown(f"**Hello, {st.session_state.user_name}**")
    st.caption(st.session_state.user_email)
    st.divider()

    if role == "admin":
        menu = ["Overview","Explore resources","Share a resource","Borrow requests",
                "My shared resources","Notifications","My profile","Admin panel"]
    else:
        menu = ["Overview","Explore resources","Share a resource","Borrow requests",
                "My shared resources","Notifications","My profile"]

    selected = st.radio("NAVIGATION",menu,label_visibility="collapsed")

    if st.button("Log out",use_container_width=True):
        logout()

    st.markdown("---")
    st.caption("Share more. Waste less. 🌱")


if selected == "Overview":
    st.markdown(f"""<div class="hero"><div class="eyebrow">COMMUNITY RESOURCE NETWORK</div>
    <h1>Good things are better when shared.</h1>
    <p>Welcome back, {st.session_state.user_name}. Discover resources, share what you have, and support your community.</p></div>""",
                unsafe_allow_html=True)

    total = query("SELECT COUNT(*) FROM resources WHERE status='Available'",one=True)[0]
    mine = query("SELECT COUNT(*) FROM resources WHERE owner_id=? AND status!='Removed'",(uid,),one=True)[0]
    sent = query("SELECT COUNT(*) FROM borrow_requests WHERE requester_id=?",(uid,),one=True)[0]
    received = query("SELECT COUNT(*) FROM borrow_requests WHERE owner_id=? AND status='Pending'",(uid,),one=True)[0]

    m1,m2,m3,m4 = st.columns(4)
    with m1: metric_card("AVAILABLE RESOURCES",total,"Ready to be discovered")
    with m2: metric_card("MY LISTINGS",mine,"Resources you've shared")
    with m3: metric_card("REQUESTS SENT",sent,"Your borrowing activity")
    with m4: metric_card("PENDING INBOX",received,"Needs your attention")

    st.write("")
    left,right = st.columns([1.3,1],gap="large")

    with left:
        st.subheader("Recently shared")
        latest = query("""SELECT r.title,r.category,r.location,u.name FROM resources r
                          JOIN users u ON r.owner_id=u.id WHERE r.status='Available'
                          ORDER BY r.id DESC LIMIT 5""")
        if latest:
            for title,cat,loc,owner in latest:
                with st.container(border=True):
                    st.markdown(f"**{title}**")
                    st.caption(f"{cat} · Shared by {owner} · {loc or 'Location not specified'}")
        else:
            st.info("Be the first to share a resource with your community.")

    with right:
        st.subheader("Your sharing impact")
        st.markdown("""<div class="resource-card">
        <div style="font-size:30px;">🌱</div><h3 style="margin:8px 0;">Small acts create a stronger community.</h3>
        <p class="muted">Every item shared can save money, reduce waste, and help someone nearby. Add a resource to get started.</p>
        </div>""",unsafe_allow_html=True)

        if st.button("＋ Share a resource",type="primary",use_container_width=True):
            st.session_state["quick_nav"] = "Share a resource"
            st.rerun()

elif selected == "Explore resources":
    explore_page()

elif selected == "Share a resource":
    add_resource_page()

elif selected == "Borrow requests":
    requests_page()

elif selected == "My shared resources":
    my_resources_page()

elif selected == "Notifications":
    notifications_page()

elif selected == "My profile":
    profile_page()

elif selected == "Admin panel":
    admin_page()
