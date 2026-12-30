# 🌱 FertiTracker — National Fertilizer Distribution Traceability System

[![Python](https://img.shields.io/badge/Python-3.11%20%7C%203.12-blue?logo=python&logoColor=white)](https://www.python.org/)
[![Django](https://img.shields.io/badge/Django-6.1-darkgreen?logo=django&logoColor=white)](https://www.djangoproject.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-14%20%7C%2015%20%7C%2016-336791?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-3.4_(Offline)-38B2AC?logo=tailwind-css&logoColor=white)](https://tailwindcss.com/)
[![i18n](https://img.shields.io/badge/Languages-Sinhala%20%7C%20Tamil%20%7C%20English-orange)](#-trilingual-localization-sinhala-tamil-english)
[![Tests](https://img.shields.io/badge/Automated_Tests-91%2F91_Passing_(28s)-success?logo=checkmarx&logoColor=white)](#-automated-testing-suite-91-tests-on-postgresql)
[![Status](https://img.shields.io/badge/Project_Status-ICT_Expo_5.0_Production_Ready-brightgreen)](#-academic-integrity--project-information)

**University Final Software Engineering Project**  
*Department of Interdisciplinary Studies, Faculty of Technological Studies, University of Vavuniya*  
*Course: TICT3153 — Software Engineering Project (ICT Expo 5.0)*  
*Author: Individual Project*

---

## 📌 Executive Summary & Problem Context

In Sri Lanka, the national fertilizer subsidy program serves as the lifeblood of paddy, tea, and vegetable agriculture. Historically, Agrarian Service Centres (ASCs) record warehouse fertilizer dispatches and farmer quota allocations in handwritten paper registers. This legacy approach introduces severe vulnerabilities across the agrarian supply chain:

- **Disconnected Traceability**: Central warehouses, transport contractors, and ASC physical storage operate in isolated data silos, making it nearly impossible to reconcile dispatched quantities against actual farmer soil application.
- **Quota Abuse & Duplicate Issues**: Paper entitlement books and tokens can be presented multiple times, forged, or traded on the black market, resulting in quota exhaustion for legitimate smallholder farmers.
- **Stock Leakage & Unreconciled Discrepancies**: In-transit loss, moisture damage, and pilferage often go undetected due to a lack of formal multi-party digital goods received notes (GRN).
- **Fertilizer Wastage (Lack of FEFO)**: Warehouse and ASC personnel issue newly delivered stock while older batches cake and degrade, causing massive write-offs of expired government subsidized fertilizer.
- **Digital Divide & Marginalization**: Conventional digital agrarian portals assume every farmer owns a 4G smartphone with uninterrupted internet, inadvertently disenfranchising elderly, disabled, or low-income farmers with basic 2G feature phones.

**FertiTracker** is a mission-critical, enterprise-grade, trilingual (Sinhala, Tamil, English) web-based traceability system engineered to address these challenges with mathematically sound concurrency controls, strict separation of duties, and universal accessibility.

---

## 🏗️ High-Level System Architecture

```mermaid
flowchart TD
    subgraph WAREHOUSE ["🏢 Central Warehouse"]
        B[Register Fertilizer Batch\nExpiry Date & FEFO] --> D[Create Stock Dispatch\nSelect Destination ASC & Bags]
    end

    subgraph TRANSIT ["🚚 Transit Logistics"]
        D -->|In-Transit Status| T[Logistics Movement Record]
    end

    subgraph ASC ["🏛️ Agrarian Service Centre (ASC)"]
        T --> R[Receive Dispatch & Reconcile\nGood vs Damaged vs Missing]
        R -->|Discrepancy Note if damaged| S[ASC Stock Ledger\nFEFO Sort & Row Lock]
        S -->|Expired Batch| WO[Head Write-Off Modal\nAppend-Only Audit Log]
    end

    subgraph FARMER_VERIFICATION ["🌾 Multi-Channel Farmer Verification"]
        F1[Smartphone Farmer] -->|Browser Camera| V1[Dynamic 60s Single-Use QR]
        F2[Keypad Phone Farmer] -->|Feature Phone SMS| V2[Keyed HMAC-SHA256 6-Digit Code]
        F3[Vulnerable / No-Phone Farmer] -->|In-Person NIC Check| V3[Two-Officer Assisted Approval]
    end

    subgraph COUNTER ["🖥️ ASC Counter Verification & Issuance"]
        V1 & V2 & V3 --> LOCK[PostgreSQL Atomic Row Lock\nSELECT FOR UPDATE]
        S --> LOCK
        LOCK --> DEDUCT[FEFO Multi-Batch Split Deduct\nFarmer Quota Remaining Reduced]
        DEDUCT --> RECEIPT[Official Government Receipt\nCryptographic SHA-256 Hash & QR]
        DEDUCT --> AUDIT[Immutable Append-Only Audit Log\nUser, IP, Action, Timestamp]
    end
```

---

## 🛠️ Technology Stack & Sri Lankan Agrarian Context

| Layer | Technology | Engineering Rationale & Agrarian Context |
|---|---|---|
| **Backend Framework** | Python 3.12 / Django 6.1 | High developer ergonomics, robust ORM, atomic transactions, enterprise security middleware, centralized RBAC decorators. |
| **Relational Database** | PostgreSQL 16 | True ACID compliance, mandatory for native row-level locking (`SELECT ... FOR UPDATE`) to prevent concurrent quota over-redemption. |
| **Frontend UI** | Django Templates + Tailwind CSS (Offline Standalone) | Mobile-first, responsive, runs 100% offline at university exhibition booths without external CDN dependencies. |
| **Internationalization** | Django i18n (`gettext`, `.po` / `.mo`) | Complete trilingual localization (සිංහල, தமிழ், English) honoring Sri Lanka's Official Languages Commission mandates. |
| **QR Engine** | Local `html5-qrcode` & `qrcode.min.js` | Direct in-browser camera scanning (`getUserMedia`) with zero app-store download barriers for counter officers. |
| **SMS Gateway** | Pluggable Backend Architecture | Built-in `SimulatedSMSBackend` with web inbox for evaluation; seamless plug-and-play driver for Mobitel m-Space / Dialog IdeaMart. |
| **Print & Export Engine** | `@media print` CSS + UTF-8 BOM CSV (`\ufeff`) | Guarantees Sinhala and Tamil glyphs open cleanly in Microsoft Excel on Windows; produces single-sheet A4 official government vouchers. |

---

## 🛡️ Role-Based Access Control (RBAC) & Separation of Duties Matrix

FertiTracker strictly enforces the **Principle of Least Privilege** and statutory **Separation of Duties** (SRS BR-02, FR-12) centrally coordinated in [`accounts/permissions.py`](accounts/permissions.py). Every operational endpoint verifies permissions on both `GET` and `POST`, returning a translated `403 Forbidden` error page upon violation:

| System Capability / Endpoint | Administrator | Warehouse Officer | ASC Counter Officer | ASC Head Officer | Ministry Auditor | Registered Farmer |
|---|:---:|:---:|:---:|:---:|:---:|:---:|
| **Officer Provisioning & Password Resets** | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
| **Toggle Cultivation Season (Maha/Yala)** | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
| **Farmer Quota CSV Import & Edit** | ✅ | ❌ | ✅ | ✅ | ❌ | ❌ |
| **Register Fertilizer Batches** | ❌ | ✅ | ❌ | ❌ | ❌ | ❌ |
| **Create Warehouse Dispatches** | ❌ | ✅ | ❌ | ❌ | ❌ | ❌ |
| **View Inventory & Dispatches** | ✅ *(Read-Only)* | ✅ | ✅ | ✅ | ✅ *(Read-Only)* | ❌ |
| **Confirm Dispatch Receipt (BR-02)** | ❌ | ❌ | ✅ *(Assigned ASC Only)* | ✅ *(Assigned ASC Only)* | ❌ | ❌ |
| **Scan Farmer Dynamic QR Code** | ❌ | ❌ | ✅ | ✅ | ❌ | ❌ |
| **Find Farmer & Dispatch SMS Backup Code** | ❌ | ❌ | ✅ | ✅ | ❌ | ❌ |
| **Initiate Officer-Assisted Issue Request** | ❌ | ❌ | ✅ | ✅ | ❌ | ❌ |
| **Approve Assisted Issue (Two-Officer Rule)** | ❌ | ❌ | ❌ | ✅ *(Different Officer)* | ❌ | ❌ |
| **Write Off Expired Stock (Modal)** | ❌ | ❌ | ❌ | ✅ *(Assigned ASC Only)* | ❌ | ❌ |
| **Audit Logs & Exception Reports** | ✅ *(Read-Only)* | ❌ | ❌ | ❌ | ✅ *(Read-Only)* | ❌ |
| **Personal QR, Entitlements & Receipts** | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ |
| **HTTP POST / Write Operations** | ✅ *(Admin Scope)* | ✅ *(WH Scope)* | ✅ *(ASC Scope)* | ✅ *(Head Scope)* | ❌ *(Strictly Blocked 403)* | ✅ *(Own QR)* |

---

## 👥 Pre-Configured Demo Credentials (DEMO ONLY)

> [!NOTE]
> All accounts below are pre-seeded for university evaluation and testing. **The password for every demo account is `Password123!`**.

| Role | Username | Password | Assigned Location | Operational Scope & Evaluation Responsibilities |
|---|---|---|---|---|
| **System Administrator** | `admin` | `Password123!` | National Headquarters | Master data, officer provisioning, season lifecycle, system audit read-only. |
| **Warehouse Officer** | `wh_officer` | `Password123!` | Northern Regional Warehouse | Batch registration, dispatch creation, dispatch manifest generation. |
| **ASC Counter Officer** | `asc_officer` | `Password123!` | Vavuniya South ASC | Receiving dispatches, QR scanning, SMS backup verification, counter issuance. |
| **ASC Head Officer** | `asc_head` | `Password123!` | Vavuniya South ASC | Counter operations, two-officer assisted approvals, expired stock write-offs. |
| **Ministry Auditor** | `auditor` | `Password123!` | Agrarian Development Dept | Strict read-only audit log inspection, discrepancy reports, batch traceability. |
| **Registered Farmer** | `farmer1` | `Password123!` | Vavuniya South ASC | Beneficiary: K. Selvaratnam (NIC: `197500001111`), dynamic QR, large text toggle. |

---

## 🚀 Key Functional Innovations & Engineering Highlights

### 1. FEFO Inventory Engine & Multi-Batch Splitting
- **First-Expired-First-Out (FEFO)**: When an issue is confirmed at the counter, `confirm_issue_distribution` retrieves active batches ordered strictly by `batch__expiry_date ASC`.
- **Automatic Multi-Batch Allocation**: If the earliest-expiring batch contains only 1 bag (50kg) and the farmer requires 2 bags (100kg), the system atomically deducts 1 bag from Batch 1 and the remaining 1 bag from Batch 2, generating distinct outbound `StockMovement` records for 100% granular traceability.
- **Automatic Expired Stock Shield**: Batches where `expiry_date < timezone.localdate()` are strictly bypassed by the allocation engine, completely preventing the issuance of degraded chemicals to farmers.

### 2. Expired Stock Head Write-Off Modal
- **Accessible Native `<dialog>` Modal**: Integrated into [`_write_off_modal.html`](templates/inventory/_write_off_modal.html), the write-off modal enforces backdrop-blur focus trapping, pre-fills product and batch metadata, and validates positive integer inputs.
- **Statutory ASC Head Restriction**: Only users with `is_asc_head=True` assigned to that specific ASC can execute write-offs. Attempts by other roles or outside ASC officers return HTTP 403.
- **Append-Only Disposal Ledger**: No database rows are deleted. The transaction decrements `ASCStock.bags_on_hand` and appends an immutable `StockMovement(movement_type='WRITE_OFF')` and `AuditLog` entry detailing the disposal justification.

### 3. Three Farmer Verification Channels (Universal Digital Inclusion)
1. **Dynamic 60-Second Single-Use QR Token**: Opaque, time-bound token generated in the farmer's browser. Verified at the counter via direct in-browser camera scanning (`html5-qrcode`). Automatically invalidated upon redemption or after 60 seconds to prevent replay attacks.
2. **Keypad Phone SMS Backup Code**: For farmers using basic 2G phones, the counter officer triggers a 6-digit verification code. Stored as a keyed **HMAC-SHA256** hash in the database (never plaintext). Rate-limited to 3 requests/hour with brute-force officer lockout after 5 consecutive incorrect attempts.
3. **Two-Officer Rule Assisted Issue**: For elderly or vulnerable farmers who arrive without any phone, an ASC Officer creates an assisted issue request with a mandatory justification. An authorized **ASC Head** (who must be a distinct individual from the requester) reviews the physical NIC and approves the request, which remains valid for 30 minutes.

### 4. Elderly Farmer Usability & Large Font Toggle (A+ / A-)
- **Accessibility Text Mode**: The farmer dashboard features an instant **"Toggle Size (A+ / A-)"** quick action that scales all text, numbers, and quota badges by 25–35% using fluid `rem` units and `.large-font-mode` CSS.
- **Touch Target Compliance**: In large font mode, all interactive buttons expand to a minimum touch target height of `52px` (`min-block-size: 52px`), ensuring effortless navigation for elderly fingers.
- **Dynamic State & Persistence**: Provides visual feedback (changing from standard amber `A+` to active emerald `A-` with ring indicator) and preserves user preferences across page reloads via `localStorage`.
- **OS Text-Scale Integration**: Implements `<meta name="text-scale" content="scale" />` in [`templates/base.html`](templates/base.html) to respect native Android and iOS accessibility font-size scaling.

### 5. Official Government-Grade Printable Receipts & GRN Manifests
- **Democratic Socialist Republic of Sri Lanka Official Letterhead**: Designed to official Department of Agrarian Development specifications, complete with national emblem styling and formal bilingual titles.
- **Single-Sheet A4 Fit (`@media print`)**: Eliminates all web chrome, navbar links, demo SMS banners, and buttons during printing. Features strict `@page { size: A4 portrait; margin: 12mm; }` and `page-break-inside: avoid` rules so vouchers fit perfectly on one sheet of paper.
- **Cryptographic Verification & Dual Signatures**:
  - **Distribution Receipt ([`receipt.html`](templates/distributions/receipt.html))**: Features a cryptographic SHA-256 verification hash, embedded QR validation code, and dual signature blocks for the Issuing Officer and Farmer thumbprint/signature.
  - **Goods Received Note Manifest ([`receive_dispatch.html`](templates/inventory/receive_dispatch.html))**: Official dispatch manifest with itemized batch ledger, discrepancy reconciliation, and dual signing lines for Warehouse Dispatcher and ASC Receiving Officer.

### 6. End-to-End Batch Traceability Lifecycle (`/distributions/reports/batch-trace/`)
- Enter or select any batch number (e.g. `UREA-2026-B01`) to inspect its complete supply chain history across 5 chronological stages:
  1. **Batch Origin**: Warehouse manufacturing/intake date, initial stock, and expiry date.
  2. **Warehouse Dispatches**: Every dispatch created, destination ASC, and in-transit tracking.
  3. **ASC Receiving Reconciliation**: Quantities received good, damaged in transit, or missing.
  4. **ASC Stock on Hand**: Current live stock distribution across all regional ASC centres.
  5. **Farmer Issuance Ledger & Write-Offs**: Timestamped receipts issued to farmers (with masked NICs) and expired stock write-offs.
- **Reconciliation Formula**: Validates that $\text{Dispatched Bags} = \text{Received Good} + \text{Damaged} + \text{Missing} + \text{In Transit}$.

### 7. Immutable Append-Only Audit Logging & Reports
- **Multi-Level Immutability**:
  - **Model Level**: `AuditLog.save()` prevents updates to existing primary keys; `AuditLog.delete()` blocks record deletion.
  - **QuerySet Level**: Custom `AuditLogQuerySet` overrides `.update()` and `.delete()` to abort bulk tampering attempts.
  - **Django Admin Level**: `AuditLogAdmin` disables add, change, and delete permissions entirely.
- **UTF-8 BOM CSV Exports (`\ufeff`)**: All CSV downloads incorporate the UTF-8 Byte Order Mark, ensuring Sinhala and Tamil characters render flawlessly in Microsoft Excel on Windows without character corruption (mojibake).

### 8. Trilingual Localization (Sinhala, Tamil, English)
- **326 Translated Strings**: Comprehensive translations compiled into `.mo` catalogs for every operational message, error, receipt, and navigation label.
- **Pure-Python Compiler ([`compile_po.py`](compile_po.py))**: Custom built compiler based on Python's `msgfmt.py`, allowing instant PO-to-MO compilation on Windows machines without installing GNU `gettext` (`msgfmt.exe`).
- **Offline Trilingual Typography**: Local offline font stylesheets (`fonts.css`) serving Inter, Noto Sans Sinhala, and Noto Sans Tamil to guarantee perfect Unicode conjunct rendering on any operating system.

---

## ⚙️ Installation & Windows Setup Guide

### 1. Prerequisites
- **Python 3.11 or 3.12** installed and added to your system `PATH`.
- **PostgreSQL 14, 15, or 16** installed and running on `localhost:5432`.
- Git installed.

### 2. Virtual Environment & Dependencies
Open PowerShell in the project directory:
```powershell
# Create virtual environment
python -m venv .venv

# Activate virtual environment
.venv\Scripts\Activate.ps1

# Upgrade pip and install required dependencies
pip install --upgrade pip
pip install -r requirements.txt
```

### 3. Environment Configuration (`.env`)
Create a `.env` file in the root folder (or duplicate `.env.example`):
```env
DEBUG=True
SECRET_KEY=django-insecure-fertitracker-secret-key-university-vavuniya-2026
DB_NAME=fertitracker_db
DB_USER=postgres
DB_PASSWORD=your_postgres_password
DB_HOST=localhost
DB_PORT=5432
DEMO_MODE=True
OTP_SECRET_KEY=fertitracker-hmac-otp-secret-key-tict3153
SMS_BACKEND=distributions.sms.SimulatedSMSBackend
LOW_STOCK_THRESHOLD_BAGS=10
NEAR_EXPIRY_DAYS=60
```

### 4. Database Setup & Translation Compilation
```powershell
# Create PostgreSQL database (if not already created)
# psql -U postgres -c "CREATE DATABASE fertitracker_db;"

# Apply database migrations
.venv\Scripts\python manage.py migrate

# Compile Sinhala and Tamil translation catalogs
.venv\Scripts\python compile_po.py
```

### 5. Seed Realistic Demo Dataset (One-Click Setup)
Initialize the complete demo dataset (warehouses, 5 Northern ASCs, batches, dispatches, 30 farmers, and role accounts). Note that `DEMO_MODE=True` is required (or pass `--force`):
```powershell
# Seed demo dataset (Idempotent: safe to run multiple times)
.venv\Scripts\python manage.py seed_demo_data --force

# Optional: To completely purge and re-seed from scratch
.venv\Scripts\python manage.py seed_demo_data --reset
```

### 6. Run the Development Server
```powershell
.venv\Scripts\python manage.py runserver
```
Open your browser and navigate to `http://127.0.0.1:8000/`.

### 7. Cloudflare Tunnel (Live Smartphone Camera Scanning at Expo)
Mobile browsers strictly enforce HTTPS before granting access to camera hardware (`navigator.mediaDevices.getUserMedia()`). For live smartphone testing or university expo demonstration:
1. Run Cloudflare Tunnel:
```powershell
cloudflared tunnel --url http://127.0.0.1:8000
```
2. Open the generated `https://xxxx-xxxx.trycloudflare.com` URL on your mobile phone.
3. Log in as `asc_officer` and test real-time optical scanning of farmer QR codes.

---

## 🧪 Automated Testing Suite (91 Tests on PostgreSQL)

> [!IMPORTANT]
> **Why PostgreSQL is Mandatory for Tests**:  
> SQLite ignores `select_for_update()` row-level locks, whereas PostgreSQL enforces true database-level lock isolation across multi-threaded transactions. FertiTracker's automated test suite runs against PostgreSQL (`test_fertitracker_db`).
> 
> **Fast Test Execution**:  
> In `config/settings.py`, an optimized `MD5PasswordHasher` is automatically engaged when running `manage.py test`, allowing the entire suite of **91 tests** to execute in just **~28 seconds**!

### Run Full Test Suite:
```powershell
.venv\Scripts\python manage.py test --noinput
```

### Expected Output:
```text
Creating test database for alias 'default'...
...........................................................................................
----------------------------------------------------------------------
Ran 91 tests in 28.398s

OK
Destroying test database for alias 'default'...
```

### Run Specific Test Modules:
```powershell
# 1. Accounts & RBAC Matrix Tests (33 tests)
.venv\Scripts\python manage.py test accounts.tests --noinput

# 2. Inventory, Dispatches & Concurrency Tests (14 tests)
.venv\Scripts\python manage.py test inventory.tests --noinput

# 3. Distributions, FEFO, Two-Officer, QR, & Receipt Tests (44 tests)
.venv\Scripts\python manage.py test distributions.tests --noinput
```

---

## 🚶 Interactive 5-Minute Evaluation Walkthrough

Follow this step-by-step evaluation script to test all roles and business rules:

```
+-----------------------------------------------------------------------------------+
|                            EVALUATION WALKTHROUGH                                 |
+-----------------------------------------------------------------------------------+
|  1. WAREHOUSE OFFICER (wh_officer / Password123!)                                |
|     -> Go to Inventory & Dispatches -> Click "+ Create Dispatch"                 |
|     -> Select Destination: Vavuniya South ASC | Product: Urea | Quantity: 20 bags |
|     -> Click "Confirm & Dispatch" -> Print Dispatch Manifest / GRN               |
|                                                                                   |
|  2. ASC COUNTER OFFICER (asc_officer / Password123!)                              |
|     -> Open Inventory -> Find incoming dispatch -> Click "Receive Dispatch"       |
|     -> Inspect bags: Enter Good: 18, Damaged: 2 -> Provide discrepancy reason     |
|     -> Submit: Usable ASC stock increases by exactly 18 bags                      |
|                                                                                   |
|  3. BENEFICIARY FARMER (farmer1 / Password123!)                                   |
|     -> Access Farmer Dashboard -> Click "Toggle Size (A+)" to test accessibility  |
|     -> View active Maha 2026/2027 entitlement balance                             |
|     -> Click "Generate Dynamic QR Code" (starts 60-second countdown)              |
|                                                                                   |
|  4. ASC COUNTER ISSUANCE (asc_officer / Password123!)                             |
|     -> Open "QR Scanner" -> Scan or paste the dynamic QR token                   |
|     -> System locks stock via FEFO and displays farmer quota                      |
|     -> Click "Confirm Issue" -> View & Print Official Government Receipt          |
|                                                                                   |
|  5. TWO-OFFICER ASSISTED ISSUE (asc_officer -> asc_head)                          |
|     -> asc_officer: Go to Find Farmer -> Select farmer without phone             |
|     -> Click "Request Assisted Issue" -> Provide mandatory reason                 |
|     -> Log in as asc_head: View Pending Approvals on Dashboard -> Click "Approve"|
|     -> asc_officer: Completes physical issuance at counter                        |
|                                                                                   |
|  6. EXPIRED STOCK WRITE-OFF (asc_head / Password123!)                             |
|     -> Open Inventory -> Identify Expired Urea batch -> Click "Write-Off"         |
|     -> Accessible modal opens: enter bags and mandatory disposal justification    |
|     -> Stock is decremented; append-only StockMovement and AuditLog are recorded  |
|                                                                                   |
|  7. AUDITOR COMPLIANCE (auditor / Password123!)                                   |
|     -> Open "Batch Traceability" -> Enter batch code (e.g. UREA-2026-B01)         |
|     -> Inspect 5-stage lifecycle reconciliation ledger                            |
|     -> Open Audit Logs -> Verify immutable security events                        |
|     -> Attempt any POST action: System refuses with HTTP 403 Forbidden            |
+-----------------------------------------------------------------------------------+
```

---

## 🔒 Production Deployment Security Check Analysis

Executing `python manage.py check --deploy` validates the application against enterprise hardening standards:

- **`mail.E001` (Email Backend)**: Configured with `console.EmailBackend` for offline evaluation. In a cloud production deployment, configure an authenticated SMTP provider (SendGrid, AWS SES, or Gov Cloud mail relay).
- **`security.W004` & `security.W008` (SSL & HSTS)**: Set `SECURE_SSL_REDIRECT = True` and `SECURE_HSTS_SECONDS = 31536000` when operating behind an HTTPS reverse proxy (Nginx or Cloudflare).
- **`security.W012` & `security.W016` (Secure Cookies)**: Enable `SESSION_COOKIE_SECURE = True` and `CSRF_COOKIE_SECURE = True` in production to ensure session cookies are only transmitted over TLS.
- **`security.W018` (DEBUG Mode)**: Set `DEBUG=False` in the production `.env` to prevent debug backtraces from leaking system internals.

---

## 🎓 University Final Viva Voce — Technical Defense & Examination Q&A

### PART 1: Expiry Management & FEFO Inventory Engine
1. **Q: Why is FEFO (First-Expired-First-Out) mathematically critical for chemical fertilizer, and how does your allocation algorithm split batches?**  
   *Answer*: Chemical fertilizers like Urea, MOP, and TSP are hygroscopic; they degrade, cake, and lose nitrogen content when stored past their expiry date. Issuing newly delivered stock while older stock sits in storage creates severe government waste. In `confirm_issue_distribution`, we query candidate stock where `batch__expiry_date >= timezone.localdate()` ordered by `expiry_date ASC` using `select_for_update()`. If the earliest-expiring batch has fewer bags than the requested issue quantity, the algorithm deducts all available bags from the first batch and automatically takes the balance from the subsequent batch. Each allocation records its own outbound `StockMovement` pointing to that specific batch for 100% granular traceability.

2. **Q: Why does the system strictly block expired batches from being issued, and how are expired bags disposed of?**  
   *Answer*: Issuing degraded fertilizer violates crop yield standards and damages soil chemistry. The verification engine strictly filters out batches where `expiry_date < today`. To account for expired bags, an authorized ASC Head (`is_asc_head=True`) executes an **Expired Stock Write-Off**. Crucially, the system does not delete database records; it records an append-only `StockMovement(movement_type='WRITE_OFF')` and an `AuditLog` entry, decrementing `bags_on_hand` while preserving complete audit history.

3. **Q: What locking mechanism guarantees that two officers cannot allocate the same stock simultaneously?**  
   *Answer*: We execute PostgreSQL's `SELECT ... FOR UPDATE` row-level locks on the candidate `ASCStock` rows inside an `@transaction.atomic` block. When Officer 1 initiates an issue, the database engine places an exclusive row lock on those stock rows. If Officer 2 attempts an issue from the same stock at the exact same millisecond, Officer 2's transaction blocks until Officer 1 commits. Officer 2 then reads the updated `bags_on_hand`, completely preventing stock overselling.

### PART 2: Role-Based Dashboards & Separation of Duties
1. **Q: How does the role-based dashboard architecture satisfy usability requirements for non-technical counter officers?**  
   *Answer*: Counter officers often possess limited digital literacy. Rather than cluttering their screens with administrative tables or warehouse metrics, the ASC Officer dashboard displays only 4 primary touch targets: a large "Scan QR" button (`min-h-[48px]`), today's issue counter, a stock balance ledger with color-coded health badges, and an incoming dispatches alert. Every other role (Warehouse Officer, Auditor, Admin, Farmer) receives an entirely different context tailored exclusively to their operational scope.

2. **Q: How does the system enforce the statutory Two-Officer Rule for assisted issues?**  
   *Answer*: When an ASC Officer requests an assisted issue for a farmer without a phone, the request is recorded with status `PENDING`. On the ASC Head dashboard, the request appears in the "Pending Approvals" review queue. An authorized ASC Head reviews the farmer's physical NIC and approves it. If the requesting officer attempts to approve their own request, the central service layer aborts with a `ValidationError("You cannot approve your own assisted issue request")`.

3. **Q: How does the Administrator dashboard enforce the single active season invariant?**  
   *Answer*: Cultivation in Sri Lanka is strictly divided into Maha and Yala. Allowing multiple active seasons creates ambiguity over quota applicability. In `toggle_season_status`, when an admin toggles a season to `ACTIVE`, the view immediately executes `Season.objects.exclude(id=season.id).update(status='CLOSED')`. Furthermore, the central `confirm_issue_distribution` atomic service directly validates `season.status == 'ACTIVE'`, ensuring that even if an outdated form is submitted, the transaction aborts.

### PART 3: Reports, Batch Traceability & Unicode Exports
1. **Q: Why is the Batch Traceability page considered the core supply chain feature of FertiTracker?**  
   *Answer*: Comprehensive traceability requires accounting for a batch from manufacture to farmer soil. On the Batch Traceability page (`/distributions/reports/batch-trace/`), entering a batch number presents a complete 5-stage chronological audit: warehouse manufacture date, dispatches to regional ASCs, receiving reconciliation (good, damaged, missing), current on-hand balances across all ASCs, farmer distribution receipts (with masked NICs), and write-offs. A reconciliation ledger proves that $\text{Dispatched} = \text{Good} + \text{Damaged} + \text{Missing} + \text{In Transit}$.

2. **Q: Why did you implement UTF-8 BOM (`\ufeff`) in CSV export, and why avoid ReportLab for PDF generation?**  
   *Answer*: Microsoft Excel on Windows defaults to legacy Windows-1252/ANSI decoding unless a UTF-8 Byte Order Mark (`\ufeff` / `utf-8-sig`) is present at the beginning of the file. Without the BOM, Sinhala and Tamil characters render as corrupted mojibake (`à¶à·...`). For PDF generation, Python libraries like ReportLab lack HarfBuzz complex text shaping for Sinhala and Tamil conjunct glyphs, causing disjointed characters. By utilizing `@media print` with browser-native `window.print()`, the browser's native font engine shapes complex Unicode conjuncts flawlessly.

3. **Q: How is the audit log viewer designed to guarantee audit integrity?**  
   *Answer*: The audit log viewer (`/distributions/audit/logs/`) is strictly read-only. There are no update or delete routes, views, or forms anywhere in the codebase. Every security event (login, token verification, stock receiving, distribution, assisted approval, write-off) is appended immutably to the `AuditLog` table with user, timestamp, client IP, and action details.

### PART 4: Accounts, Security Hardening & Farmer Inclusion
1. **Q: How does the system secure temporary officer credentials and protect against privilege misuse?**  
   *Answer*: Only an Administrator can provision officer accounts. The system generates a cryptographically secure 12-character random temporary password (`secrets.token_urlsafe(9)`) displayed exactly once in an ephemeral flash message, with `must_change_password=True`. Upon first login, `login_view` detects this flag and redirects the officer to a mandatory change password screen governed by Django's strict password validators. Officers cannot access operational views until they change their password.

2. **Q: How are farmer accounts registered, and how are activation OTPs secured against brute-force attacks?**  
   *Answer*: Farmers are registered by an ASC Officer, who validates their Sri Lankan NIC against both legacy (9-digit + V/X) and modern (12-digit) formats. Registered farmer accounts start strictly `INACTIVE` (`is_account_active=False`). When activating an account or resetting a password, the system generates a 6-digit OTP stored in the database as a keyed HMAC-SHA256 hash using a server secret from settings/env (preventing rainbow table reversal if the DB is compromised). Security controls include timing-safe comparison (`hmac.compare_digest`), 5-minute expiry, brute-force lockout after 5 failed attempts, and rate limiting (max 3 OTP requests per NIC per hour).

3. **Q: Why is phone-number updating restricted, and how is session hijacking prevented?**  
   *Answer*: Fertilizer subsidies attract identity fraud. A rogue officer could change a farmer's phone number to their own device and intercept SMS tokens. Therefore, updating a phone number requires the officer to explicitly check an "I verified the original NIC in person" declaration, which writes an immutable `AuditLog` record containing both the old and new masked numbers (`077****233` -> `071****677`). For session security, idle sessions expire after 30 minutes (`SESSION_COOKIE_AGE = 1800`), redirecting the user to `/login/` with a friendly translated alert (`?next=...`).

---

## 📁 Project Directory Structure

```text
fertitracker/
├── accounts/                   # Authentication, RBAC, User Profiles & Roles
│   ├── models.py               # Custom User (Roles: ADMIN, WAREHOUSE, ASC, AUDITOR, FARMER)
│   ├── permissions.py          # Central RBAC Matrix & Decorators (role_required, asc_required)
│   ├── views.py                # Dashboard, Login, Forced Password Change, Officer Management
│   └── tests.py                # RBAC enforcement, lockout, OTP rate-limit tests
├── config/                     # Project Configuration Root
│   ├── settings.py             # Settings (i18n, PostgreSQL, Password Hashers, Middleware)
│   ├── urls.py                 # Master URL routing with i18n patterns
│   └── wsgi.py                 # WSGI production application entry point
├── core/                       # Shared Domain Logic, Validators & Seeds
│   ├── models.py               # TimeStampedModel base
│   ├── validators.py           # Sri Lankan NIC validator (Old 9+V/X & New 12-digit)
│   └── management/commands/    # Management commands
│       └── seed_demo_data.py   # One-click idempotent master & demo dataset seeder
├── distributions/              # Farmer Quotas, QR/SMS Tokens & Issuance
│   ├── models.py               # Season, Farmer, Entitlement, QRToken, Distribution, AuditLog
│   ├── services.py             # Atomic issue transactions, FEFO multi-batch allocation engine
│   ├── sms.py                  # Pluggable SMS backend (SimulatedSMSBackend)
│   ├── views.py                # QR Scanner, Farmer Dashboard, Assisted Issues, Reports, Audit
│   └── tests.py                # FEFO, concurrency, two-officer, receipt, font toggle tests
├── inventory/                  # Fertilizer Batches, Dispatches & ASC Stocks
│   ├── models.py               # Warehouse, ASCCentre, Product, Batch, Stock, Dispatch, Movement
│   ├── services.py             # Dispatch receiving & reconciliation, write-off service
│   ├── views.py                # Inventory list, dispatch receiving, write-off modal handler
│   └── tests.py                # Discrepancy, dispatch receiving, concurrency tests
├── locale/                     # Trilingual Translation Catalogs
│   ├── si/LC_MESSAGES/         # Sinhala translations (django.po, django.mo)
│   └── ta/LC_MESSAGES/         # Tamil translations (django.po, django.mo)
├── static/                     # Offline Static Assets (Zero External CDN Dependency)
│   ├── css/                    # Typography & print styling
│   ├── fonts/                  # Inter, Noto Sans Sinhala, Noto Sans Tamil local webfonts
│   ├── js/                     # html5-qrcode.min.js, qrcode.min.js
│   └── vendor/                 # Tailwind CSS offline standalone runtime
├── templates/                  # Modular Semantic HTML5 Templates
│   ├── base.html               # Global layout, i18n language bar, @media print stylesheet
│   ├── accounts/               # Login, role-specific dashboards, officer provisioning
│   ├── distributions/          # QR scanner, farmer dashboard, receipt, reports, audit logs
│   └── inventory/              # Inventory list, receive dispatch manifest, _write_off_modal.html
├── compile_po.py               # Pure-Python PO-to-MO compiler (runs without msgfmt.exe)
├── manage.py                   # Django CLI management entry point
├── requirements.txt            # Python dependencies (Django, psycopg2-binary, django-environ)
└── README.md                   # Complete system documentation & viva defense guide
```

---

## 📜 Academic Integrity & Project Information

- **Degree Program**: Bachelor of Information and Communication Technology (Honours) / BSc in ICT
- **Course**: TICT3153 — Software Engineering Project
- **Academic Institution**: Department of Interdisciplinary Studies, Faculty of Technological Studies, University of Vavuniya, Sri Lanka
- **Exhibition**: ICT Expo 5.0, University of Vavuniya
- **Stakeholder Beneficiary**: Department of Agrarian Development, Ministry of Agriculture, Sri Lanka
- **License**: Academic & Government Prototype — Department of Agrarian Development, Sri Lanka

---
*Developed with ❤️ for the resilient farming community of Sri Lanka.*
