# Product Requirement Document (PRD)

## Project Name: Hyperlocal Monopolistic Marketplace (Local Area E-Commerce)

**Version:** 1.0

**Target Architecture:** Python Flask, SQLite, HTML5, CSS3, Vanilla JavaScript

**Deployment Target:** Docker / VPS

---

## 1. Executive Summary & Objective

Is project ka maqsad ek aisa local e-commerce web platform banana hai jo local area ke customers ko unki zaroorat ka saaman (Kirana, Cakes, Veggies, Electronics) 30-45 minutes mein deliver kare.

### Core Product Strategy (Monopolistic Model)

Market ki har niche/category ke liye **sirf ek hi premium aur trusted local vendor/shop** se exclusive tie-up kiya jayega. Isse vendors ke beech ka competition khatam hoga, unka platform par trust badhega aur customer ko high-quality product delivery milegi.

---

## 2. User Personas & Core Workflows

Application ke andar total char (4) distinct roles/interfaces honge:

### 2.1 Customer (End User)

- **Goal:** Apne local area ke exclusive shops se saaman browse karna aur fast order karna.
- **Core Flow:** Mobile Web App open karna $\rightarrow$ Category select karna $\rightarrow$ Items select karke Cart mein add karna $\rightarrow$ Address field fill karna $\rightarrow$ Payment Mode (COD / Online) select karke Order Place karna $\rightarrow$ Live tracking screen dekhna.

### 2.2 Vendor (Dukan Wala)

- **Goal:** Naye orders ka alert turant pana, unhe accept karna, pack karna aur stock status manage karna.
- **Core Flow:** Dashboard open rakhna $\rightarrow$ Naye order par Sound Alert $\rightarrow$ Order Accept karna $\rightarrow$ Packaging complete karke "Mark as Ready" click karna $\rightarrow$ System se generated **Pickup OTP** screen par dekhna.

### 2.3 Delivery Partner (Delivery Boy)

- **Goal:** Ready orders ko pick karna aur sahi customer tak safe aur verified delivery pahunchana.
- **Core Flow:** Delivery panel par notification dekhna $\rightarrow$ Order accept karna $\rightarrow$ Dukan par jaakar **Pickup OTP** enter karna $\rightarrow$ Customer ke ghar pahunch kar **Delivery OTP** enter karke order close karna.

### 2.4 Super Admin (Aapka Control Panel)

- **Goal:** Saari exclusive shops onboarding, analytics track karna, commission calculation, aur dispute settlement handle karna.

---

## 3. Detailed Feature Requirements (Scope)

### Module 1: Customer Web App

| Feature ID | Feature Name | Description | Tech Requirement |
| --- | --- | --- | --- |
| **CUST-001** | Responsive Category UI | Landing page par Kirana, Veggies, Cake aur Electronics ke clean cards honge (Glassmorphic dark design layout). | HTML/CSS Media Queries |
| **CUST-002** | Monopolistic Routing | Agar user "Kirana" par click karega, toh direct us area ki fixed single shop ki inventory open ho jayegi. | Flask Dynamic Routing (`/shop/<shop_id>`) |
| **CUST-003** | Cart & Checkout | Items quantity add/subtract karne ka logic, Order Summary display aur Single-page Address form. | JS LocalStorage / Session |
| **CUST-004** | Live Status Timeline | Order place hone ke baad ek visual tracker/timeline status change dikhayega: `Pending` $\rightarrow$ `Accepted` $\rightarrow$ `Ready` $\rightarrow$ `Out for Delivery` $\rightarrow$ `Delivered`. | JS Polling (Interval API check) |

### Module 2: Vendor Panel

| Feature ID | Feature Name | Description | Tech Requirement |
| --- | --- | --- | --- |
| **VEND-001** | Real-time Order Alert | Jaise hi database mein status `PENDING` hoga, vendor screen par loud beep/alert sound sound chalega aur accept/reject pop-up aayega. | JS Fetch/Interval + HTML5 Audio API |
| **VEND-002** | Inventory Toggle | Vendor dukan par koi item khatam hone par single click se use app par `Invisible/Out of Stock` mark kar sakega. | Database `is_available` Boolean update |
| **VEND-003** | Order Ready & OTP | Order pack karne ke baad vendor "Mark as Ready" karega, jisse screen par 4-digit numeric **Pickup OTP** flash hoga. | Backend random numeric generator |

### Module 3: Delivery Dashboard

| Feature ID | Feature Name | Description | Tech Requirement |
| --- | --- | --- | --- |
| **DELV-001** | Job Pool | `READY_FOR_PICKUP` status wale orders active delivery boys ki screen par dikhenge. Koi ek hi boy use claim/accept kar sakta hai. | Database Row Locking logic |
| **DELV-002** | Double OTP Validation | 1. Dukan se product lete waqt delivery boy vendor ka Pickup OTP enter karega. <br>2. Customer ko deliver karte waqt unke phone par aaya Delivery OTP enter karega. | Backend API validation strings |

---

## 4. Database Schema Structure (SQLite Blueprint)

Relations aur data tracking ke liye niche diye gaye tabular design ko implement kiya jayega:

### Users Table

| Column | Type | Constraints |
| --- | --- | --- |
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `name` | TEXT | NOT NULL |
| `phone` | TEXT | UNIQUE, NOT NULL |
| `address` | TEXT | NOT NULL |

### Shops Table

| Column | Type | Constraints |
| --- | --- | --- |
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `shop_name` | TEXT | NOT NULL |
| `category` | TEXT | NOT NULL (KIRANA, CAKE, VEGGIES, etc.) |
| `commission_pct` | REAL | DEFAULT 5.0 |

### Products Table

| Column | Type | Constraints |
| --- | --- | --- |
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `shop_id` | INTEGER | FOREIGN KEY REFERENCES shops(id) |
| `name` | TEXT | NOT NULL |
| `price` | REAL | NOT NULL |
| `is_available` | BOOLEAN | DEFAULT TRUE |

### Orders Table (State Machine Master)

| Column | Type | Constraints |
| --- | --- | --- |
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `customer_id` | INTEGER | FOREIGN KEY REFERENCES users(id) |
| `shop_id` | INTEGER | FOREIGN KEY REFERENCES shops(id) |
| `delivery_boy_id` | INTEGER | NULLABLE (Assigned post-acceptance) |
| `total_amount` | REAL | NOT NULL |
| `status` | TEXT | DEFAULT 'PENDING' |
| `pickup_otp` | TEXT | 4 Digits |
| `delivery_otp` | TEXT | 4 Digits |
| `created_at` | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP |

---

## 5. Non-Functional & Operational Requirements

1. **Performance & Real-Time Sync:**
Kyunki ham heavy WebSockets setups se bach rahe hain shuruat mein, frontend JavaScript har 10 seconds mein database poll karegi (`/api/check-orders`). Server par load na bade, isliye query optimized honi chahiye.
2. **Mobile First UI Design:**
95% users, vendors aur delivery boys mobile par browser chalayenge. Isliye design completely responsive, fast-loading aur finger-tap friendly hona chahiye (Buttons bade aur clear hone chahiye).
3. **Security Constraints:**
    - `/vendor/` aur `/delivery/` routes bina role-based authentication/session check ke access nahi hone chahiye.
    - OTP endpoints rate-limited hone chahiye taaki koi loop chala kar hit na kar sake.

---

## 6. Phase 1 Launch MVP Milestones

- **Milestone 1:** Flask core routing aur SQLite database setup (All tables configuration).
- **Milestone 2:** Vendor Dashboard design aur JS polling automatic notification sound logic execution.
- **Milestone 3:** Customer checkout flow aur Order state management validation (OTP triggers setup).
- **Milestone 4:** Local market testing with 1 Kirana Shop and 2 delivery boy mocks.