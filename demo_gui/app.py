"""
DAMG 6210 | Massachusetts Health Network | Group 4
Team: Eda Imer, Khushi Trivedi, Harper Eskey

P6 presentation site, rebuilt from the team slide deck: title and team, the four talk
sections, the live demo console and a closing page.
The demo page calls the database objects from psm_script.sql:
  RegisterPatient, ScheduleAppointment, RecordPayment   (stored procedures)
  CalculatePatientAge, CalculateBillBalance,
  CountPatientAppointments                              (UDFs)
  PatientAppointmentReport, PatientDiagnosisReport,
  BillingPaymentReport                                  (views)
  UpdateBillStatus                                      (trigger on PAYMENT)

Run:
  python3 app.py
It installs any missing packages, then opens the site in your browser.
Keep the assets folder (erd.png, dashboard.png, eda.jpg, harper.jpg, khushi.jpg) next to this file.
Connection defaults can be set with environment variables:
  MHN_SERVER, MHN_PORT, MHN_USER, MHN_PASSWORD, MHN_DATABASE
"""

import importlib.util
import os
import subprocess
import sys

# Install missing packages

REQUIRED = {"streamlit": "streamlit", "pymssql": "pymssql", "pandas": "pandas"}  # import name: pip name
missing = [pip_name for module, pip_name in REQUIRED.items() if importlib.util.find_spec(module) is None]
if missing:
    print(f"Installing missing packages: {', '.join(missing)}")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", *missing])
    except subprocess.CalledProcessError:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "--user", *missing])
    importlib.invalidate_caches()

import streamlit as st
from streamlit import runtime

# Started with "python app.py": relaunch through Streamlit so the site opens
if not runtime.exists():
    sys.exit(subprocess.call([sys.executable, "-m", "streamlit", "run", os.path.abspath(__file__)]))

from datetime import date, datetime, time
from decimal import Decimal
from pathlib import Path

import pandas as pd
import pymssql

HERE = Path(__file__).parent
ASSETS = HERE / "assets"

st.set_page_config(page_title="Massachusetts Health Network", page_icon="🩺", layout="wide")


# Look and feel (matches the deck: cyan, white and yellow; Playfair Display and Lato)

import base64


def b64(name):
    path = ASSETS / name
    return base64.b64encode(path.read_bytes()).decode() if path.exists() else ""


TEAM = [
    ("Eda Imer", "eda.jpg", "edaimer9"),
    ("Harper Eskey", "harper.jpg", "harpereskey"),
    ("Khushi Trivedi", "khushi.jpg", "kt413"),
]

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@600;700;800&family=Lato:wght@400;700;900&family=JetBrains+Mono:wght@400;500&display=swap');

:root {
  --cyan: #01AFD1;
  --cyan-deep: #007C99;
  --cyan-ink: #005A70;
  --cyan-soft: #E2F6FA;
  --yellow: #EDEF00;
  --ink: #0F2A36;
  --muted: #557080;
  --paper: #F4FAFC;
  --line: #D7E9EF;
  --coral: #ED561B;
}

html, body, [class*="css"], .stMarkdown, p, li, label { font-family: 'Lato', system-ui, sans-serif; }
.stApp { background: var(--paper); }
.block-container { padding-top: 2rem; max-width: 1240px; }
.stAppDeployButton, #MainMenu, footer { display: none !important; }
code, pre, .stCode { font-family: 'JetBrains Mono', ui-monospace, monospace !important; }
h1, h2, h3 { font-family: 'Playfair Display', Georgia, serif !important; color: var(--cyan-ink) !important; }

/* Title slide */
.hero {
  position: relative; overflow: hidden; color: #fff; border-radius: 28px; padding: 64px 60px 56px; margin-bottom: 34px;
  background:
    radial-gradient(700px 320px at 92% 0%, rgba(255,255,255,.22), transparent 60%),
    radial-gradient(900px 380px at 0% 110%, rgba(0,60,80,.55), transparent 60%),
    linear-gradient(135deg, #01AFD1 0%, #0093B4 55%, #006E8A 100%);
  box-shadow: 0 28px 60px -28px rgba(0,90,112,.7);
}
.hero::after { content: ""; position: absolute; right: -80px; bottom: -120px; width: 380px; height: 380px; border-radius: 50%;
               border: 48px solid rgba(255,255,255,.07); }
.hero .eyebrow { font-weight: 900; letter-spacing: .2em; text-transform: uppercase; font-size: .8rem; color: var(--yellow); }
.hero h1 { color: #fff !important; font-size: 3.6rem; line-height: 1.04; margin: .5rem 0 0; max-width: 820px; }
.hero .bar { width: 64px; height: 5px; background: #fff; border-radius: 3px; margin: 1.4rem 0 1.3rem; }
.hero p { font-size: 1.2rem; max-width: 740px; color: #EAFBFF; line-height: 1.6; margin: 0; }
.hero .course { margin-top: 1.6rem; font-size: 1.35rem; font-weight: 700; color: var(--yellow); }

/* Section header */
.sechead { display: flex; align-items: flex-end; gap: 1rem; margin: .3rem 0 .4rem; }
.sechead .num { font-family: 'Playfair Display', serif; font-size: 3.4rem; font-weight: 800; color: var(--cyan); line-height: .9; }
.sechead .title { font-family: 'Playfair Display', serif; font-size: 2.5rem; font-weight: 700; color: var(--cyan-ink); line-height: 1.05; }
.sechead .title small { font-family: 'Lato', sans-serif; font-size: 1rem; font-weight: 700; color: var(--muted); letter-spacing: .04em; margin-left: .4rem; }
.sechead .time { margin-left: auto; font-size: .8rem; font-weight: 700; color: var(--cyan-ink); background: #fff;
                 border: 1px solid var(--line); padding: .32rem .8rem; border-radius: 999px; white-space: nowrap; }
.underbar { width: 56px; height: 5px; background: var(--cyan); border-radius: 3px; margin: .9rem 0 1.5rem; }
.lede { font-size: 1.15rem; color: var(--ink); line-height: 1.65; max-width: 920px; margin-bottom: 1.6rem; }

/* Team */
.team { display: grid; grid-template-columns: repeat(3, 1fr); gap: 22px; margin: .4rem 0 1rem; }
.person { background: #fff; border: 1px solid var(--line); border-radius: 24px; padding: 30px 20px 26px; text-align: center;
          box-shadow: 0 12px 30px -22px rgba(0,90,112,.5); transition: transform .2s ease, box-shadow .2s ease; }
.person:hover { transform: translateY(-4px); box-shadow: 0 22px 40px -24px rgba(0,90,112,.6); }
.person img { width: 168px; height: 168px; object-fit: cover; object-position: center top; border-radius: 50%;
              border: 6px solid #fff; box-shadow: 0 0 0 4px var(--cyan); }
.person .name { font-family: 'Playfair Display', serif; font-weight: 700; font-size: 1.4rem; color: var(--ink); margin-top: 1rem; }
.person .gh { font-size: .85rem; color: var(--muted); margin-top: .2rem; }

/* Cards and stats */
.card { background: #fff; border: 1px solid var(--line); border-radius: 22px; padding: 26px 28px; height: 100%;
        box-shadow: 0 10px 28px -22px rgba(0,90,112,.45); }
.card h4 { font-family: 'Lato', sans-serif; font-size: .8rem; font-weight: 900; letter-spacing: .14em; text-transform: uppercase;
           color: var(--cyan-deep); margin: 0 0 .9rem; }
.card ul { margin: 0; padding-left: 1.1rem; } .card li { color: var(--ink); line-height: 1.55; margin-bottom: .5rem; }
.card li b { color: var(--cyan-ink); }
.card .foot { margin-top: 1rem; padding-top: .9rem; border-top: 1px dashed var(--line); color: var(--ink); font-size: .95rem; }

.stat { background: #fff; border: 1px solid var(--line); border-radius: 18px; padding: 18px 20px; height: 100%; }
.stat .v { font-family: 'Playfair Display', serif; font-size: 2.2rem; font-weight: 800; color: var(--cyan-ink); line-height: 1.1; }
.stat .l { font-size: .85rem; color: var(--muted); font-weight: 700; margin-top: .25rem; }
.stat.accent { background: var(--cyan-deep); border-color: var(--cyan-deep); }
.stat.accent .v { color: #fff; } .stat.accent .l { color: #CFF3FB; }

.area { background: #fff; border: 1px solid var(--line); border-left: 6px solid var(--cyan); border-radius: 16px; padding: 16px 18px; height: 100%; }
.area .t { font-weight: 900; color: var(--cyan-ink); font-size: 1.05rem; }
.area .d { color: var(--ink); font-size: .95rem; margin-top: .3rem; line-height: 1.5; }

.rel { display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin: .2rem 0 1.4rem; }
.rel > div { background: #fff; border: 1px solid var(--line); border-radius: 16px; padding: 14px 16px; }
.rel .c { font-family: 'Playfair Display', serif; font-weight: 800; font-size: 1.5rem; color: var(--cyan); }
.rel .e { font-family: 'JetBrains Mono', monospace; font-size: .8rem; font-weight: 500; color: var(--ink); margin-top: .2rem; }
.rel .n { font-size: .8rem; color: var(--muted); margin-top: .25rem; }

.why { border-left: 4px solid var(--cyan); background: #fff; border-radius: 0 14px 14px 0; padding: 14px 18px; margin: .2rem 0 1rem;
       color: var(--ink); font-size: 1rem; line-height: 1.6; }
.why b { color: var(--cyan-ink); }

.insight { display: flex; gap: 14px; align-items: flex-start; background: #fff; border: 1px solid var(--line);
           border-radius: 16px; padding: 16px 18px; margin-bottom: 12px; }
.insight .ico { font-size: 1.5rem; line-height: 1; } .insight b { color: var(--cyan-ink); }
.insight p { margin: .15rem 0 0; color: var(--muted); font-size: .95rem; line-height: 1.5; }

.thanks { text-align: center; padding: 70px 20px 40px; }
.thanks h1 { font-size: 4rem; margin: 0; }
.thanks p { color: var(--muted); font-size: 1.15rem; }
.faces { display: flex; justify-content: center; gap: 28px; margin: 28px 0 6px; flex-wrap: wrap; }
.faces div { text-align: center; font-weight: 700; color: var(--ink); }
.faces img { width: 120px; height: 120px; border-radius: 50%; object-fit: cover; object-position: center top;
             border: 5px solid #fff; box-shadow: 0 0 0 3px var(--cyan); display: block; margin: 0 auto .6rem; }

.footer-note { color: var(--muted); font-size: .82rem; text-align: center; margin-top: 2.5rem; }

div[data-testid="stMetric"] { background: #fff; border: 1px solid var(--line); border-radius: 18px; padding: 16px 18px; }
div[data-testid="stMetricValue"] { font-family: 'Playfair Display', serif; color: var(--cyan-ink); }
button[kind="primary"], [data-testid="stBaseButton-primary"] { background: var(--cyan-deep) !important; border-color: var(--cyan-deep) !important; }
.stTabs [data-baseweb="tab"] { font-weight: 700; }
.stTabs [aria-selected="true"] { color: var(--cyan-deep) !important; }
[data-testid="stImage"] img { border-radius: 16px; border: 1px solid var(--line); background: #fff; }
@media (max-width: 900px) { .team, .rel { grid-template-columns: 1fr; } .hero h1 { font-size: 2.4rem; } }
</style>
""", unsafe_allow_html=True)


def html(markup):
    # strip indentation and blank lines so Markdown never reads the HTML as a code block
    flat = "\n".join(line.strip() for line in markup.splitlines() if line.strip())
    st.markdown(flat, unsafe_allow_html=True)


def section_header(num, title, minutes, small=""):
    sub = f"<small>// {small}</small>" if small else ""
    html(f'<div class="sechead"><span class="num">{num}</span><span class="title">{title}{sub}</span>'
         f'<span class="time">⏱ {minutes}</span></div><div class="underbar"></div>')


def bullets_card(heading, items, foot=""):
    lis = "".join(f"<li>{i}</li>" for i in items)
    foot_html = f'<div class="foot">{foot}</div>' if foot else ""
    html(f'<div class="card"><h4>{heading}</h4><ul>{lis}</ul>{foot_html}</div>')


def stat(value, label, accent=False):
    html(f'<div class="stat{" accent" if accent else ""}"><div class="v">{value}</div><div class="l">{label}</div></div>')


def next_button(label, page):
    st.write("")
    _, right = st.columns([4, 1])
    if right.button(f"{label}  →", type="primary"):
        st.switch_page(page)


# SQL shown on the Implementation page, taken directly from the GitHub repo

REPO = "https://github.com/harpereskey/DAMG6210-MassHealthDatabase"

# Exact copies of the repo's SQL (main branch, Dec 5 2026). When app.py sits in the repo
# (demo_gui/ next to the .sql files), the excerpts are read live from those files instead,
# so the site always shows what is committed.
EMBEDDED = {
    "SQL_DDL": "CREATE TABLE BILL (\n    BillID              INT IDENTITY(1,1)             NOT NULL,\n    VisitID             INT             NOT NULL,\n    BillDate            DATE            NOT NULL CONSTRAINT DF_BILL_Date DEFAULT (CAST(GETDATE() AS DATE)),\n    TotalAmount         DECIMAL(10,2)   NOT NULL,\n    Status              VARCHAR(20)     NOT NULL CONSTRAINT DF_BILL_Status DEFAULT ('Unpaid'),  -- intentional denormalization\n    CONSTRAINT PK_BILL PRIMARY KEY (BillID),\n    CONSTRAINT FK_BILL_VISIT FOREIGN KEY (VisitID) REFERENCES VISIT (VisitID),\n    -- a visit generates zero or one bill\n    CONSTRAINT UQ_BILL_Visit UNIQUE (VisitID),\n    CONSTRAINT CK_BILL_Amount CHECK (TotalAmount >= 0),\n    CONSTRAINT CK_BILL_Status CHECK (Status IN ('Unpaid', 'Partially Paid', 'Paid'))\n);\n\nCREATE TABLE PAYMENT (\n    PaymentID           INT IDENTITY(1,1)             NOT NULL,\n    BillID              INT             NOT NULL,\n    Amount              DECIMAL(10,2)   NOT NULL,\n    PaymentDate         DATE            NOT NULL CONSTRAINT DF_PAYMENT_Date DEFAULT (CAST(GETDATE() AS DATE)),\n    PaymentType         VARCHAR(20)     NOT NULL,\n    CONSTRAINT PK_PAYMENT PRIMARY KEY (PaymentID),\n    CONSTRAINT FK_PAYMENT_BILL FOREIGN KEY (BillID) REFERENCES BILL (BillID),\n    CONSTRAINT CK_PAYMENT_Amount CHECK (Amount > 0),\n    -- discriminator for the disjoint PAYMENT subtypes\n    CONSTRAINT CK_PAYMENT_Type CHECK (PaymentType IN ('INSURANCE', 'PATIENT'))\n);\n\nCREATE TABLE INSURANCE_PAYMENT (\n    PaymentID           INT             NOT NULL,\n    PatientInsuranceID  INT             NOT NULL,\n    ClaimNumber         VARCHAR(30)     NOT NULL,\n    AmountApproved      DECIMAL(10,2)   NULL,\n    CONSTRAINT PK_INSURANCE_PAYMENT PRIMARY KEY (PaymentID),\n    CONSTRAINT FK_INSURANCE_PAYMENT_PAYMENT FOREIGN KEY (PaymentID) REFERENCES PAYMENT (PaymentID) ON DELETE CASCADE,\n    CONSTRAINT FK_INSURANCE_PAYMENT_POLICY FOREIGN KEY (PatientInsuranceID) REFERENCES PATIENT_INSURANCE (PatientInsuranceID),\n    CONSTRAINT UQ_INSURANCE_PAYMENT_Claim UNIQUE (ClaimNumber),\n    CONSTRAINT CK_INSURANCE_PAYMENT_Amount CHECK (AmountApproved IS NULL OR AmountApproved >= 0)\n);\n\nCREATE TABLE PATIENT_PAYMENT (\n    PaymentID           INT             NOT NULL,\n    PaymentMethod       VARCHAR(20)     NOT NULL,\n    ReceiptNumber       VARCHAR(30)     NULL,\n    CONSTRAINT PK_PATIENT_PAYMENT PRIMARY KEY (PaymentID),\n    CONSTRAINT FK_PATIENT_PAYMENT_PAYMENT FOREIGN KEY (PaymentID) REFERENCES PAYMENT (PaymentID) ON DELETE CASCADE,\n    CONSTRAINT CK_PATIENT_PAYMENT_Method CHECK (PaymentMethod IN ('Cash', 'Credit Card', 'Debit Card', 'Check', 'Online'))\n);",
    "SQL_PROC": "CREATE PROCEDURE RecordPayment\n    @BillID INT,\n    @Amount DECIMAL(10,2),\n    @PaymentMethod VARCHAR(20),\n    @ReceiptNumber VARCHAR(30),\n    @Message VARCHAR(500) OUTPUT\nAS\nBEGIN\n    DECLARE @PaymentID INT;\n\n    BEGIN TRY\n        BEGIN TRANSACTION;\n\n        INSERT INTO PAYMENT\n            (BillID, Amount, PaymentType)\n        VALUES\n            (@BillID, @Amount, 'PATIENT');\n\n        SET @PaymentID = SCOPE_IDENTITY();\n\n        INSERT INTO PATIENT_PAYMENT\n            (PaymentID, PaymentMethod, ReceiptNumber)\n        VALUES\n            (@PaymentID, @PaymentMethod, @ReceiptNumber);\n\n        COMMIT TRANSACTION;\n\n        SET @Message = 'Payment recorded successfully';\n    END TRY\n\n    BEGIN CATCH\n        IF @@TRANCOUNT > 0\n            ROLLBACK TRANSACTION;\n\n        SET @Message = 'Error occurred during payment: '\n                       + ERROR_MESSAGE();\n    END CATCH\nEND;",
    "SQL_TRIGGER": "CREATE TRIGGER UpdateBillStatus\nON PAYMENT\nAFTER INSERT, UPDATE, DELETE\nAS\nBEGIN\n    UPDATE BILL\n    SET Status =\n        CASE\n            WHEN ISNULL(\n                (SELECT SUM(Amount)\n                 FROM PAYMENT\n                 WHERE PAYMENT.BillID = BILL.BillID), 0\n            ) >= TotalAmount\n                THEN 'Paid'\n\n            WHEN ISNULL(\n                (SELECT SUM(Amount)\n                 FROM PAYMENT\n                 WHERE PAYMENT.BillID = BILL.BillID), 0\n            ) > 0\n                THEN 'Partially Paid'\n\n            ELSE 'Unpaid'\n        END\n    WHERE BillID IN\n    (\n        SELECT BillID FROM inserted\n        UNION\n        SELECT BillID FROM deleted\n    );\nEND;",
    "SQL_ENCRYPT": "-- Create a database master key\n\nIF NOT EXISTS\n(\n    SELECT * FROM sys.symmetric_keys\n    WHERE name = '##MS_DatabaseMasterKey##'\n)\nBEGIN\n    CREATE MASTER KEY\n    ENCRYPTION BY PASSWORD = 'MHN_Demo_Key_2026!Secure';\nEND;\nGO\n\n-- Create a certificate for encryption\n\nIF NOT EXISTS\n(\n    SELECT * FROM sys.certificates\n    WHERE name = 'PatientCertificate'\n)\nBEGIN\n    CREATE CERTIFICATE PatientCertificate\n    WITH SUBJECT = 'Patient Data Encryption';\nEND;\nGO\n\n-- Create an AES-256 symmetric key\n\nIF NOT EXISTS\n(\n    SELECT * FROM sys.symmetric_keys\n    WHERE name = 'PatientSymmetricKey'\n)\nBEGIN\n    CREATE SYMMETRIC KEY PatientSymmetricKey\n    WITH ALGORITHM = AES_256\n    ENCRYPTION BY CERTIFICATE PatientCertificate;\nEND;\nGO\n\n-- Add a column to store encrypted email addresses\n\nIF COL_LENGTH('PATIENT', 'EncryptedEmail') IS NULL\nBEGIN\n    ALTER TABLE PATIENT\n    ADD EncryptedEmail VARBINARY(256);\nEND;\nGO\n\n-- Open the symmetric key\n\nOPEN SYMMETRIC KEY PatientSymmetricKey\nDECRYPTION BY CERTIFICATE PatientCertificate;\n\n-- Encrypt existing patient email addresses\n\nUPDATE PATIENT\nSET EncryptedEmail = EncryptByKey\n(\n    Key_GUID('PatientSymmetricKey'),\n    Email\n)\nWHERE Email IS NOT NULL;\n\n-- Close the symmetric key\n\nCLOSE SYMMETRIC KEY PatientSymmetricKey;\nGO",
    "SQL_INDEXES": "-- Index 1: Improve patient searches by last name\n\nDROP INDEX IF EXISTS IX_Patient_LastName ON PATIENT;\nGO\n\nCREATE NONCLUSTERED INDEX IX_Patient_LastName\nON PATIENT (LastName);\nGO\n\n\n-- Index 2: Improve appointment searches by patient ID\n\nDROP INDEX IF EXISTS IX_Appointment_PatientID ON APPOINTMENT;\nGO\n\nCREATE NONCLUSTERED INDEX IX_Appointment_PatientID\nON APPOINTMENT (PatientID);\nGO\n\n\n-- Index 3: Improve payment searches by bill ID\n\nDROP INDEX IF EXISTS IX_Payment_BillID ON PAYMENT;\nGO\n\nCREATE NONCLUSTERED INDEX IX_Payment_BillID\nON PAYMENT (BillID);"
}

EXCERPTS = {
    "SQL_DDL": ("create_tables.sql", "CREATE TABLE BILL (", "GO", False),
    "SQL_PROC": ("psm_script.sql", "CREATE PROCEDURE RecordPayment", "END;", True),
    "SQL_TRIGGER": ("psm_script.sql", "CREATE TRIGGER UpdateBillStatus", "END;", True),
    "SQL_ENCRYPT": ("encryption_script.sql", "-- Create a database master key",
                    "CLOSE SYMMETRIC KEY PatientSymmetricKey;\nGO", True),
    "SQL_INDEXES": ("indexes_script.sql", "-- Index 1", "ON PAYMENT (BillID);", True),
}


def repo_sql(key):
    """Return (sql, file name) for an excerpt, read from the repo file when available."""
    fname, start, end, include_end = EXCERPTS[key]
    path = HERE.parent / fname
    try:
        text = path.read_text().replace("\r\n", "\n")
        a = text.index(start)
        b = text.index(end, a) + (len(end) if include_end else 0)
        return text[a:b].rstrip(), fname
    except (OSError, ValueError):
        return EMBEDDED[key], fname


def show_sql(key):
    sql, fname = repo_sql(key)
    st.code(sql, language="sql")
    st.caption(f"Source: [{fname}]({REPO}/blob/main/{fname.replace(' ', '%20')}) in our GitHub repo")


# Home: title slide + meet the team

def page_home():
    html("""
    <div class="hero">
      <div class="eyebrow">Northeastern University · Final Project</div>
      <h1>Massachusetts Health Network Database</h1>
      <div class="bar"></div>
      <p>One integrated SQL Server database that follows every patient from booking to payment.</p>
      <div class="course">DAMG 6210</div>
    </div>
    """)
    html('<h2 style="margin:0">Meet the Team</h2><div class="underbar"></div>')
    people = "".join(
        f'<div class="person"><img src="data:image/jpeg;base64,{b64(img)}" alt="{name}">'
        f'<div class="name">{name}</div><div class="gh">@{gh}</div></div>'
        for name, img, gh in TEAM)
    html(f'<div class="team">{people}</div>')
    next_button("Project overview", PAGES["overview"])


# 01 Project overview

def page_overview():
    section_header("01", "Project Overview", "~2 min")

    c = st.columns(4)
    with c[0]: stat("26", "relational tables", accent=True)
    with c[1]: stat("4", "business areas")
    with c[2]: stat("3 · 3 · 3 · 1", "procedures · views · functions · trigger")
    with c[3]: stat("AES 256", "encrypted patient data")
    st.write("")

    left, right = st.columns(2, gap="large")
    with left:
        bullets_card("Objective", [
            "One integrated database for a <b>Massachusetts healthcare network</b>",
            "Replaces scattered records for scheduling, clinical care, and billing",
            "Gives a single, consistent view of each patient from booking to payment",
        ])
        st.write("")
        bullets_card("Problem it solves", [
            "Patient, clinical, and billing data live in separate systems, which leads to <b>duplicates and errors</b>",
            "Hard to answer basic questions such as <b>unpaid bills, provider workload, and common diagnoses</b>",
            "Sensitive patient data needs proper protection",
        ])
    with right:
        areas = [
            ("👤 Patients", "Demographics, insurance, allergies, vaccinations"),
            ("🩺 Staff", "Doctors, nurses, receptionists, lab technicians"),
            ("🏥 Care delivery", "Appointments, visits, vitals, diagnoses, prescriptions, lab tests"),
            ("💳 Billing", "Bills, insurance payments, patient payments"),
        ]
        blocks = "".join(f'<div class="area" style="margin-bottom:12px"><div class="t">{t}</div><div class="d">{d}</div></div>'
                         for t, d in areas)
        html(f'<div class="card"><h4>Scope: 26 tables across 4 areas</h4>{blocks}'
             '<div class="foot"><b>Built in SQL Server</b> with stored procedures, triggers, indexes, and '
             'encrypted patient data</div></div>')

    next_button("ERD & design", PAGES["design"])


# 02 ERD and design artifacts

def page_design():
    section_header("02", "ERD & Design Artifacts", "~2 min")

    html("""
    <div class="rel">
      <div><div class="c">1 : M</div><div class="e">Patient → Appointment</div><div class="n">A patient books many appointments</div></div>
      <div><div class="c">1 : 0..1</div><div class="e">Appointment → Visit</div><div class="n">A no show never becomes a visit</div></div>
      <div><div class="c">1 : M</div><div class="e">Visit → Vitals, Rx, Labs</div><div class="n">Clinical records hang off the visit</div></div>
      <div><div class="c">1 : M</div><div class="e">Bill → Payment</div><div class="n">Partial and split payments</div></div>
    </div>
    """)

    st.image(str(ASSETS / "erd.png"), caption="Final logical ERD")
    st.write("")

    a, b = st.columns(2, gap="large")
    with a:
        bullets_card("Design choices", [
            "<b>Supertype / subtype:</b> Staff → Doctor, Nurse, Receptionist, Lab Tech; Payment → Insurance, Patient",
            "<b>Bridge tables</b> resolve M:N (allergies, vaccines, insurance, diagnoses, visit staff)",
        ])
    with b:
        bullets_card("Normalization: 3NF", [
            "Atomic attributes and lookup tables",
            "<b>Insurance Payment links to Patient Insurance</b>, which removes a transitive dependency",
            "PK, FK, UNIQUE, and CHECK constraints",
        ])

    next_button("Implementation", PAGES["impl"])


# 03 Implementation

def page_impl():
    section_header("03", "Implementation", "~2 min", "Design → SQL Server")

    c = st.columns(5)
    with c[0]: stat("26", "tables", accent=True)
    with c[1]: stat("3", "stored procedures")
    with c[2]: stat("3", "views")
    with c[3]: stat("3", "functions")
    with c[4]: stat("1", "DML trigger")
    st.write("")

    t1, t2, t3 = st.tabs(["🧱 Database integrity", "⚡ Automating workflows", "🔐 Security & performance"])

    with t1:
        left, right = st.columns([2, 3], gap="large")
        with left:
            bullets_card("Physical implementation and database integrity", [
                "<b>Relational schema:</b> 26 relational tables implemented in Microsoft SQL Server",
                "<b>Data integrity:</b> primary and foreign keys enforce relationships",
                "<b>Validation:</b> CHECK constraints enforce valid data values",
            ], foot="<b>Business value:</b> consistent, reliable healthcare records")
        with right:
            show_sql("SQL_DDL")

    with t2:
        left, right = st.columns([2, 3], gap="large")
        with left:
            bullets_card("Advanced SQL functionality", [
                "<b>Stored procedures:</b> registration, scheduling and payment processing",
                "<b>Views and functions:</b> reusable reporting and business calculations",
                "<b>DML triggers:</b> automatic billing status updates",
            ], foot="<b>Technical spotlight:</b> RecordPayment, transactional consistency")
        with right:
            sub1, sub2 = st.tabs(["RecordPayment", "UpdateBillStatus trigger"])
            with sub1: show_sql("SQL_PROC")
            with sub2: show_sql("SQL_TRIGGER")

    with t3:
        left, right = st.columns([2, 3], gap="large")
        with left:
            bullets_card("Protecting sensitive data and supporting efficient queries", [
                "<b>Column level encryption:</b> AES 256 encryption of patient email addresses",
                "<b>Nonclustered indexes:</b> support patient, appointment and payment searches",
                "<b>Database level controls:</b> centralized integrity and operational safeguards",
            ], foot="<b>Business value:</b> stronger data protection and efficient access")
        with right:
            sub1, sub2 = st.tabs(["Encryption", "Indexes"])
            with sub1: show_sql("SQL_ENCRYPT")
            with sub2: show_sql("SQL_INDEXES")

    next_button("Data insights", PAGES["insights"])


# 04 Insights

def page_insights():
    section_header("04", "Data Insights & Visualizations", "~1 min")
    html("""<p class="lede">Our Tableau dashboard reads straight from the three reporting views and covers
    January 2025 to November 2026.</p>""")

    c = st.columns(5)
    with c[0]: stat("4,080", "appointments")
    with c[1]: stat("$889K", "total billed")
    with c[2]: stat("89.8%", "collected", accent=True)
    with c[3]: stat("$90.4K", "outstanding")
    with c[4]: stat("7.2%", "no show rate")
    st.write("")

    left, right = st.columns([3, 2], gap="large")
    with left:
        st.image(str(ASSETS / "dashboard.png"), caption="Tableau: Operations and Billing dashboard")
    with right:
        st.markdown("### What leadership should take away")
        insights = [
            ("💵", "Self pay is the largest payer.",
             "Patients paid about $200K directly, roughly double Medicare, Harvard Pilgrim, BCBS of MA or MassHealth."),
            ("🧾", "$90K is still open.",
             "Most bills are paid in full; partially paid and unpaid bills are the follow up list."),
            ("🩺", "Workload is lopsided.",
             "The three busiest providers carry far more appointments than the rest."),
            ("📈", "Demand peaks in late fall and winter.",
             "Completed visits climb then, while cancellations and no shows stay low and flat."),
            ("🦠", "Primary care drives volume.",
             "Urinary tract infection, pharyngitis and low back pain lead primary diagnoses."),
        ]
        for ico, head, body in insights:
            html(f'<div class="insight"><div class="ico">{ico}</div><div><b>{head}</b><p>{body}</p></div></div>')

    next_button("Live demo", PAGES["demo"])


# Thank you

def page_thanks():
    faces = "".join(f'<div><img src="data:image/jpeg;base64,{b64(img)}" alt="{name}">{name}</div>'
                    for name, img, _ in TEAM)
    html(f"""
    <div class="thanks">
      <h1>Thank You!</h1>
      <div class="underbar" style="margin:1.2rem auto"></div>
      <p style="font-size:1.6rem;color:var(--cyan-ink);font-weight:700">Questions?</p>
      <div class="faces">{faces}</div>
      <p>DAMG 6210 · Massachusetts Health Network Database</p>
    </div>
    """)


# 05 Live demo

DEFAULTS = {
    "srv": os.getenv("MHN_SERVER", "localhost"),
    "port": os.getenv("MHN_PORT", "14330"),
    "user": os.getenv("MHN_USER", "sa"),
    "pwd": os.getenv("MHN_PASSWORD", ""),
    "db": os.getenv("MHN_DATABASE", "MassHealthNetwork"),
}
for k, v in DEFAULTS.items():
    st.session_state.setdefault(k, v)


def connect():
    # autocommit so the procedures' own BEGIN/COMMIT TRANSACTION decide what is saved
    s = st.session_state
    return pymssql.connect(server=s.srv, port=s.port, user=s.user, password=s.pwd,
                           database=s.db, autocommit=True, as_dict=True, login_timeout=5)


def query(sql, params=None):
    """Run a batch and return the last result set as a DataFrame."""
    with connect() as conn:
        cur = conn.cursor()
        cur.execute("SET NOCOUNT ON; " + sql, params)
        rows = []
        while True:
            try:
                rows = cur.fetchall()
            except pymssql.OperationalError:
                pass  # statement with no result set
            if not cur.nextset():
                break
        return pd.DataFrame(rows)


def scalar(sql, params=None):
    df = query(sql, params)
    return None if df.empty else df.iloc[0, 0]


def run_proc(call, params):
    """Call a procedure that has an @Message OUTPUT parameter and return the message."""
    sql = f"DECLARE @m VARCHAR(500); EXEC {call}, @Message = @m OUTPUT; SELECT @m AS Message;"
    return scalar(sql, params)


def show_message(msg):
    if msg and msg.lower().startswith("error"):
        st.error(msg)
    else:
        st.success(msg)


def money(x):
    return f"${Decimal(x or 0):,.2f}"


BILL_SQL = """
    SELECT BillID, PatientID, PatientName, BillDate, TotalAmount, TotalPaid,
           dbo.CalculateBillBalance(BillID) AS Balance, Status
    FROM BillingPaymentReport WHERE BillID = %s;
"""


def page_demo():
    head, gear = st.columns([5, 1])
    with head:
        section_header("05", "Live Demo", "2 min max")
    with gear:
        st.write("")
        with st.popover("⚙️ Connection"):
            st.text_input("Server", key="srv")
            st.text_input("Port", key="port")
            st.text_input("User", key="user")
            st.text_input("Password", key="pwd", type="password")
            st.text_input("Database", key="db")

    try:
        scalar("SELECT 1 AS ok")
    except Exception as exc:  # noqa: BLE001
        st.error(f"Could not connect to SQL Server. Open ⚙️ Connection to check the settings.\n\n{exc}")
        return

    html('<div class="why">A front desk console with no business logic of its own: every button below calls a '
         'stored procedure, function, view or the trigger inside <b>MassHealthNetwork</b>.</div>')

    kpi = query("""
        SELECT COUNT(*) AS Bills, SUM(TotalAmount) AS Billed,
               SUM(TotalPaid) AS Collected, SUM(OutstandingBalance) AS Outstanding
        FROM BillingPaymentReport;
    """).iloc[0]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Patients", f"{scalar('SELECT COUNT(*) AS n FROM PATIENT'):,}")
    c2.metric("Total billed", money(kpi.Billed))
    c3.metric("Collected", money(kpi.Collected))
    c4.metric("Outstanding", money(kpi.Outstanding))

    tab_bill, tab_patient, tab_appt, tab_reports = st.tabs(
        ["💳 Billing", "🧑 Register patient", "📅 Schedule appointment", "📊 Reports"])

    # Billing: RecordPayment + UpdateBillStatus trigger + CalculateBillBalance
    with tab_bill:
        left, right = st.columns([1, 2], gap="large")

        with left:
            st.markdown("#### Pick a bill")
            open_bills = query("""
                SELECT TOP 200 BillID FROM BillingPaymentReport
                WHERE Status <> 'Paid' ORDER BY BillID DESC;
            """)
            options = open_bills["BillID"].tolist() if not open_bills.empty else []
            current = st.session_state.get("bill_id")
            if current is not None and current not in options:
                options.insert(0, current)  # keep showing a bill the demo just paid off
            bill_id = st.selectbox("Open bills (newest first)", options,
                                   index=options.index(current) if current in options else 0)
            if bill_id != current:
                st.session_state.bill_id = bill_id
                st.session_state.last_payment = None

            with st.expander("Create a fresh demo bill"):
                st.caption("Adds a completed appointment, a visit and an unpaid bill, so the demo starts clean.")
                demo_patient = st.number_input("Patient ID", min_value=1, value=1, step=1)
                demo_amount = st.number_input("Bill total ($)", min_value=1.0, value=200.0, step=10.0)
                if st.button("Create demo bill"):
                    new_id = scalar("""
                        DECLARE @a INT, @v INT;
                        INSERT INTO APPOINTMENT (PatientID, StaffID, AppointmentDateTime, Reason, Status)
                        VALUES (%s, (SELECT MIN(StaffID) FROM DOCTOR), SYSDATETIME(), 'Demo visit', 'Completed');
                        SET @a = SCOPE_IDENTITY();
                        INSERT INTO VISIT (AppointmentID, CheckInTime, CheckOutTime)
                        VALUES (@a, SYSDATETIME(), DATEADD(MINUTE, 30, SYSDATETIME()));
                        SET @v = SCOPE_IDENTITY();
                        INSERT INTO BILL (VisitID, TotalAmount, Status) VALUES (@v, %s, 'Unpaid');
                        SELECT CAST(SCOPE_IDENTITY() AS INT) AS BillID;
                    """, (int(demo_patient), Decimal(str(demo_amount))))
                    st.session_state.bill_id = int(new_id)
                    st.session_state.last_payment = None
                    st.rerun()

        with right:
            if bill_id is None:
                st.info("No open bills. Create a demo bill on the left.")
            else:
                bill = query(BILL_SQL, (int(bill_id),)).iloc[0]
                last = st.session_state.get("last_payment")
                st.markdown(f"#### Bill #{bill.BillID} · {bill.PatientName}")

                m1, m2, m3, m4 = st.columns(4)
                m1.metric("Total", money(bill.TotalAmount))
                m2.metric("Paid", money(bill.TotalPaid))
                if last and last["bill"] == bill.BillID:
                    m3.metric("Balance (UDF)", money(bill.Balance),
                              delta=f"-{money(last['amount'])}", delta_color="inverse")
                    m4.metric("Status (trigger)", bill.Status,
                              delta=f"was {last['before']}" if last["before"] != bill.Status else None,
                              delta_color="off")
                else:
                    m3.metric("Balance (UDF)", money(bill.Balance))
                    m4.metric("Status (trigger)", bill.Status)

                with st.form("pay"):
                    st.markdown("**Record a patient payment** · `EXEC RecordPayment`")
                    f1, f2, f3 = st.columns(3)
                    default_amt = float(min(Decimal("50"), bill.Balance)) if bill.Balance > 0 else 1.0
                    amount = f1.number_input("Amount ($)", min_value=0.01, value=default_amt, step=10.0)
                    method = f2.selectbox("Method", ["Credit Card", "Debit Card", "Cash", "Check", "Online"])
                    receipt = f3.text_input("Receipt #", f"DEMO-{datetime.now():%H%M%S}")
                    if st.form_submit_button("Record payment", type="primary"):
                        before = bill.Status
                        msg = run_proc(
                            "RecordPayment @BillID = %s, @Amount = %s, @PaymentMethod = %s, @ReceiptNumber = %s",
                            (int(bill.BillID), Decimal(str(amount)), method, receipt))
                        if msg and msg.lower().startswith("error"):
                            st.error(msg)
                        else:
                            st.session_state.bill_id = int(bill.BillID)
                            st.session_state.last_payment = {"bill": bill.BillID, "amount": amount, "before": before}
                            st.toast(msg)
                            st.rerun()

                st.markdown("**Payment history**")
                st.dataframe(query("""
                    SELECT p.PaymentID, p.PaymentDate, p.PaymentType, p.Amount,
                           COALESCE(pp.PaymentMethod, ic.CompanyName) AS PaidBy
                    FROM PAYMENT p
                    LEFT JOIN PATIENT_PAYMENT pp ON pp.PaymentID = p.PaymentID
                    LEFT JOIN INSURANCE_PAYMENT ip ON ip.PaymentID = p.PaymentID
                    LEFT JOIN PATIENT_INSURANCE pi ON pi.PatientInsuranceID = ip.PatientInsuranceID
                    LEFT JOIN INSURANCE_COMPANY ic ON ic.InsuranceCompanyID = pi.InsuranceCompanyID
                    WHERE p.BillID = %s ORDER BY p.PaymentID;
                """, (int(bill.BillID),)), hide_index=True)

    # Register patient: RegisterPatient + CalculatePatientAge
    with tab_patient:
        with st.form("register"):
            st.markdown("**New patient** · `EXEC RegisterPatient`")
            a, b = st.columns(2)
            first = a.text_input("First name")
            last_name = b.text_input("Last name")
            dob = a.date_input("Date of birth", value=date(2000, 1, 1),
                               min_value=date(1900, 1, 1), max_value=date(2100, 1, 1))
            gender = b.selectbox("Gender", ["Female", "Male", "Other", "Prefer not to say"])
            phone = a.text_input("Phone", max_chars=15)
            submitted = st.form_submit_button("Register", type="primary")
        if submitted:
            msg = run_proc(
                "RegisterPatient @FirstName = %s, @LastName = %s, @DateOfBirth = %s, @Gender = %s, @Phone = %s",
                (first, last_name, dob, gender, phone or None))
            show_message(msg)
            if msg and not msg.lower().startswith("error"):
                st.dataframe(query("""
                    SELECT TOP 1 PatientID, FirstName, LastName, DateOfBirth,
                           dbo.CalculatePatientAge(PatientID) AS Age
                    FROM PATIENT WHERE FirstName = %s AND LastName = %s
                    ORDER BY PatientID DESC;
                """, (first, last_name)), hide_index=True)
        st.caption("Try a future date of birth: the CK_PATIENT_DOB check rejects it and the procedure rolls back.")

    # Schedule appointment: ScheduleAppointment + CountPatientAppointments + view
    with tab_appt:
        doctors = query("""
            SELECT s.StaffID, s.FirstName + ' ' + s.LastName + ' (' + d.Specialty + ')' AS Label
            FROM STAFF s JOIN DOCTOR d ON d.StaffID = s.StaffID ORDER BY s.LastName;
        """)
        labels = doctors.set_index("StaffID").Label
        with st.form("schedule"):
            st.markdown("**Book an appointment** · `EXEC ScheduleAppointment`")
            a, b = st.columns(2)
            pid = a.number_input("Patient ID", min_value=1, value=1, step=1)
            staff = b.selectbox("Doctor", doctors["StaffID"].tolist(), format_func=lambda i: labels[i])
            d = a.date_input("Date", value=date.today())
            t = b.time_input("Time", value=time(10, 0))
            reason = st.text_input("Reason", "Annual checkup")
            booked = st.form_submit_button("Schedule", type="primary")
        if booked:
            show_message(run_proc(
                "ScheduleAppointment @PatientID = %s, @StaffID = %s, @AppointmentDateTime = %s, @Reason = %s",
                (int(pid), int(staff), datetime.combine(d, t), reason)))
        st.caption("Try patient 99999: the foreign key rejects it and the procedure returns the error message.")

        count = scalar("SELECT dbo.CountPatientAppointments(%s) AS n", (int(pid),))
        st.markdown(f"**Patient {int(pid)} has {count} appointments** (`CountPatientAppointments`)")
        st.dataframe(query("""
            SELECT TOP 10 AppointmentID, StaffName, AppointmentDateTime, Reason, Status
            FROM PatientAppointmentReport WHERE PatientID = %s
            ORDER BY AppointmentDateTime DESC;
        """, (int(pid),)), hide_index=True)

    # Reports: the three views
    with tab_reports:
        view = st.radio("View", ["BillingPaymentReport", "PatientAppointmentReport", "PatientDiagnosisReport"],
                        horizontal=True)
        pid_filter = st.number_input("Filter by Patient ID (0 = all)", min_value=0, value=0, step=1)
        where = "WHERE PatientID = %s" if pid_filter else ""
        df = query(f"SELECT TOP 500 * FROM {view} {where};", (int(pid_filter),) if pid_filter else None)
        st.dataframe(df, hide_index=True)

    next_button("Thank you", PAGES["thanks"])


# Navigation

PAGES = {
    "home": st.Page(page_home, title="Home", icon="🏠", url_path="home", default=True),
    "overview": st.Page(page_overview, title="Overview", icon="🏥", url_path="overview"),
    "design": st.Page(page_design, title="ERD & Design", icon="🧩", url_path="design"),
    "impl": st.Page(page_impl, title="Implementation", icon="⚙️", url_path="implementation"),
    "insights": st.Page(page_insights, title="Insights", icon="📊", url_path="insights"),
    "demo": st.Page(page_demo, title="Live Demo", icon="🚀", url_path="demo"),
    "thanks": st.Page(page_thanks, title="Q&A", icon="🙌", url_path="thanks"),
}

try:
    nav = st.navigation(list(PAGES.values()), position="top")
except TypeError:  # older Streamlit without top navigation
    nav = st.navigation(list(PAGES.values()))
nav.run()
