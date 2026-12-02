import difflib
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

GEMINI_API_KEY = os.environ["GEMINI_API_KEY"].strip()
SUPABASE_URL = os.environ["SUPABASE_URL"].strip().rstrip("/")
SUPABASE_KEY = os.environ["SUPABASE_KEY"].strip()
TARGET_SUBJECT = os.environ.get("TARGET_SUBJECT", "Ancient Indian History").strip()
TARGET_UNIT = os.environ.get("TARGET_UNIT", "Auto (Next Uncovered Unit)").strip()
CUSTOM_TOPIC = os.environ.get("CUSTOM_TOPIC", "").strip()

IST = timezone(timedelta(hours=5, minutes=30))
PRIMARY_MODEL = "gemini-3.8-flash"
ACTIVE_MODEL = PRIMARY_MODEL

# Strictly aligned to APPSC Group-II Notification No. 37/2026 (Annexure-II)
# Excludes Current Affairs and Mental Ability as requested.
SUBJECT_BATCH_TOPICS = {
    "Ancient Indian History": [
        "Salient features of Indus Valley Civilization: town planning, economy, trade, script, seals, and religion",
        "Vedic Age: Rigvedic vs Later Vedic polity, economy, social structure, religion, and Vedic literature",
        "Emergence of Buddhism: teachings, Four Noble Truths, Eightfold Path, Buddhist Councils, sects, and literature",
        "Emergence of Jainism: Tirthankaras, doctrines (Anekantavada, Syadvada), councils, sects, and literature",
        "Mauryan Empire: administration, Arthashastra, Ashoka's Dhamma, inscriptions, and socio-economic conditions",
        "Mauryan Empire: art, architecture (pillars, stupas, caves), literature, and causes of decline",
        "Gupta Empire: political achievements, administration, land grants, and socio-economic & religious conditions",
        "Gupta Empire: art, temple architecture, Sanskrit literature, and science/mathematics",
        "Harshavardhana and his Achievements: military campaigns, administration, Kannauj/Prayag assemblies, and Xuanzang's account",
        "Harshavardhana's cultural & literary contributions (Banabhatta, Harsha's plays, Nalanda patronage) & comparative Gupta-Harsha administration",
    ],
    "Medieval Indian History (Basic)": [
        "The Chola Administrative System (basic): central/provincial governance, Kudavolai/village assemblies, and navy",
        "Delhi Sultanate (basic): major dynasties & rulers from Slave to Lodi, Iqta system, and basic administration",
        "Delhi Sultanate (basic): socio-economic and religious conditions, Indo-Islamic art, architecture, and literature",
        "The Mughal Empire (basic): major rulers from Babur to Aurangzeb, Mansabdari & Jagirdari basics, and revenue",
        "The Mughal Empire (basic): socio-economic & religious policies (Sulh-i-kul), art, architecture, and Persian/regional literature",
        "Bhakti Movement (basic): Alvars, Nayanars, Nirguna & Saguna saints (Kabir, Nanak, Mirabai, Chaitanya, Ramananda)",
        "Sufi Movement (basic): Chishti and Suhrawardi silsilas, major saints, khanqahs, and cultural synthesis",
        "Shivaji and the rise of Maratha Empire (basic): Ashtapradhan, Chauth & Sardeshmukhi, and military/fort administration",
        "Advent of Europeans (basic): Portuguese, Dutch, English, and French arrival, early factories, and trade rivalry",
        "Integrated Basic Medieval Revision: Chola, Sultanate, Mughal, Bhakti-Sufi, and Maratha foundational concepts",
    ],
    "Modern Indian History": [
        "1857 Revolt and its Impact: causes, major centres, leaders, suppression, and Government of India Act 1858",
        "Rise and Consolidation of British Power in India: Plassey, Buxar, Subsidiary Alliance, Doctrine of Lapse, and annexations",
        "Changes in Administration, Social and Cultural Spheres under British Rule: Acts (1773-1935), civil services, judiciary, education, press",
        "Social and Religious Reform Movements in the 19th and 20th Century: Brahmo Samaj, Arya Samaj, Satyashodhak, Aligarh, Ramakrishna, and temple entry",
        "Indian National Movement (1885-1915): INC founding, Moderates vs Extremists, Swadeshi & Boycott, Surat Split, Revolutionary Phase I",
        "Indian National Movement (1916-1929): Home Rule, Lucknow Pact, Gandhian Satyagrahas, Non-Cooperation, Swarajists, Simon Commission, Nehru Report",
        "Indian National Movement (1930-1942): Civil Disobedience, Round Table Conferences, 1935 Act, 1937 Elections, August Offer, Cripps Mission",
        "Indian National Movement (1942-1947): Quit India, Subhas Chandra Bose & INA, RIN Mutiny, Cabinet Mission, Mountbatten Plan & key contributors across regions",
        "Post-Independence Consolidation and Reorganization within the country: integration of princely states, Patel, Hyderabad/Junagadh/Kashmir",
        "Post-Independence Reorganization: Linguistic Provinces Commission, JVP, SRC 1953, States Reorganisation Act 1956, and language policy",
    ],
    "Indian Geography": [
        "General & Physical Geography: The Earth in our Solar System, Interior of the Earth, and Major Landforms and their features",
        "Climatology & Oceanography: Structure and Composition of Atmosphere, Weather/Climate, Ocean Water (Tides, Waves, Currents)",
        "India Physical Geography: Major Physiographic features (Himalayas, Northern Plains, Peninsular Plateau, Coastal Plains, Islands)",
        "India Drainage, Climate, Soils & Vegetation: Himalayan & Peninsular rivers, Monsoon, Indian soils, and natural vegetation",
        "Natural Hazards and Disasters in India and their Management (earthquakes, cyclones, floods, droughts, landslides)",
        "Economic Geography of India: Natural resources (minerals & energy) and their distribution across India",
        "Economic Geography of India: Agriculture and Agro-based Activities, cropping patterns, Green Revolution, and irrigation",
        "Economic Geography of India: Distribution of Major Industries, Major Industrial Regions, Transport, Communication, Tourism and Trade",
        "Human Geography of India: Human Development, Demographics, Census patterns, Urbanization and Migration",
        "Human Geography of India: Racial, Tribal, Religious and Linguistic groups across India",
    ],
    "AP Geography": [
        "Andhra Pradesh Physical Geography: Major Physiographic features (Coastal Plains, Eastern Ghats, Rayalaseema plateau)",
        "Andhra Pradesh Climate, Drainage System (Godavari, Krishna, Penna, Vamsadhara, Nagavali), Soils and Vegetation",
        "Natural Hazards and Disasters in Andhra Pradesh (cyclones, coastal erosion, droughts, floods) and their Management",
        "Economic Geography of AP: Natural resources (barytes, limestone, bauxite, mica, uranium, KG Basin gas) and their distribution",
        "Economic Geography of AP: Agriculture and Agro-based Activities, cropping patterns, horticulture, aquaculture, and irrigation projects",
        "Economic Geography of AP: Distribution of Major Industries, Industrial Corridors (VCIC, CBIC), and SEZs",
        "Economic Geography of AP: Transport, Communication, Major/Minor Ports, Tourism and Trade",
        "Human Geography of AP: Human Development indicators, Demographics, Urbanization and Migration trends",
        "Human Geography of AP: Tribal, Religious and Linguistic groups (Agency tracts, PVTGs, 26-district demographic profile)",
        "Integrated AP Physical, Economic & Human Geography synthesis (resource-industry-district linkages)",
    ],
    "Indian Society": [
        "Structure of Indian Society: Family and Marriage (types, functions, changing patterns, legal frameworks)",
        "Structure of Indian Society: Kinship systems (North vs South India), Caste (varna, jati, mobility, Sanskritisation)",
        "Structure of Indian Society: Tribe, Ethnicity, Religion and Women in Indian Society",
        "Social Issues: Casteism, Communalism and Regionalisation in India (causes, manifestations, remedies)",
        "Social Issues: Crime against Women, legal protections, and gender-based violence",
        "Social Issues: Child Abuse and Child Labour (causes, constitutional & statutory safeguards, POCSO/CLPR)",
        "Social Issues: Youth Unrest and Agitation (educational, employment, and socio-political dimensions)",
        "Welfare Mechanism: Public Policies and Welfare Programmes for inclusive social development",
        "Welfare Mechanism: Constitutional and Statutory Provisions for Scheduled Castes (SCs), Scheduled Tribes (STs), and BCs",
        "Welfare Mechanism: Constitutional and Statutory Provisions for Minorities, Women, Disabled (RPwD) and Children",
    ],
    "AP History": [
        "Unit 1: Pre-Historic Cultures, The Satavahanas & The Ikshvakus — Socio-Economic and Religious Conditions, Literature, Art and Architecture",
        "Unit 1: The Vishnukundins, The Eastern Chalukyas of Vengi, and Andhra Cholas — Society, Religion, Telugu Language, Art and Architecture",
        "Unit 2: Major and Minor dynasties of Andhradesa (11th to 16th centuries A.D.) — Kakatiyas, Reddis, Velamas, Vijayanagara polity",
        "Unit 2: Socio-Religious & Economic Conditions, Growth of Telugu Language & Literature, Art and Architecture in Andhradesa (11th-16th c.)",
        "Unit 3: Advent of Europeans, Trade centers, Andhra under the Company, 1857 Revolt & its Impact on Andhra, Establishment of British Rule",
        "Unit 3: Socio-Cultural Awakening, Justice Party/Self-Respect Movement, Growth of Nationalist Movement in Andhra (1885-1947)",
        "Unit 3: Role of Socialists, Communists, Anti-Zamindari & Kisan Movements, Nationalist Poetry, Revolutionary Literature, Nataka Samasthalu & Women",
        "Unit 4: Origin and Growth of Andhra Movement, Role of Andhra Mahasabhas, Prominent Leaders, Events leading to Andhra State 1953",
        "Unit 4: Role of Press & News Papers in Andhra Movement, Role of Library Movement, and Folk and Tribal Culture",
        "Unit 5: Formation of AP State — Visalandhra Mahasabha, SRC Recommendations, Gentlemen Agreement, and Social & Cultural Events (1956-2014)",
    ],
    "Polity": [
        "Unit 6: Nature of Indian Constitution, Constitutional Development, Salient features, and Preamble",
        "Unit 6: Fundamental Rights, Directive Principles of State Policy and their relationship, Fundamental Duties, Amendment & Basic Structure",
        "Unit 7: Structure & Functions of Indian Government — Legislative (Unicameral, Bicameral) & Executive (Parliamentary system)",
        "Unit 7: Judiciary — Supreme Court, High Courts, Judicial Review, and Judicial Activism",
        "Unit 8: Distribution of Legislative & Executive Powers between Union and States; Legislative, Administrative & Financial Relations",
        "Unit 8: Powers and Functions of Constitutional Bodies, Human Rights Commission, RTI, Lokpal and Lok Ayukta",
        "Unit 9: Center-State Relations & Need for Reforms — Rajmannar Committee, Sarkaria Commission, M.M. Punchchi Commission, Unitary & Federal features",
        "Unit 9: Indian Political Parties, Party System, Recognition of National & State Parties, Elections, Electoral Reforms, and Anti-Defection Law",
        "Unit 10: Centralization vs Decentralization, Community Development Programme, Balwant Rai Mehta & Ashok Mehta Committees",
        "Unit 10: 73rd and 74th Constitutional Amendment Acts and their Implementation (Panchayati Raj & Urban Local Bodies)",
    ],
    "Indian Economy": [
        "Unit 1: National Income of India — Concept, Measurement, Occupational Pattern & Sectoral Distribution of Income",
        "Unit 1: Economic Growth & Development, Strategy of Planning in India, New Economic Reforms 1991, Decentralization of Financial Resources, NITI Aayog",
        "Unit 2: Functions and Measures of Money Supply, RBI (Functions, Monetary Policy and Control of Credit), Indian Banking Structure & Reforms",
        "Unit 2: Inflation (Causes & Remedies), India's Fiscal Policy (Fiscal Imbalance, Deficit Finance, FRBM)",
        "Unit 2: Indian Tax Structure, Goods and Services Tax (GST), Recent Indian Budget, India's Balance of Payments (BOP) & FDI",
        "Unit 3: Indian Agriculture — Cropping Pattern, Agricultural Production & Productivity",
        "Unit 3: Agricultural Finance and Marketing in India (Issues & Initiatives), Agricultural Pricing & Policy (MSP, Procurement, Issue Price, PDS)",
        "Unit 3: Industrial Development in India — Patterns and Problems, New Industrial Policy 1991, Disinvestment",
        "Unit 3: Ease of Doing Business, Industrial Sickness (Causes, Consequences and Remedial Measures)",
        "Unit 3: Services Sector — Growth and Contribution of Services Sector in India, Role of IT and ITES Industry in Development",
    ],
    "AP Economy": [
        "Unit 4: Structure and Growth of AP Economy — Gross State Domestic Product (GSDP) and Sectoral Contribution, AP Per Capita Income (PCI)",
        "Unit 4: AP State Revenue (Tax and Non-Tax Revenue), AP State Expenditure, Debts and Interest Payments",
        "Unit 4: Central Assistance, Projects of External Assistance, and Recent AP Budget",
        "Unit 5: Production Trends of Agriculture and Allied Sectors in AP, Cropping Pattern, and Rural Credit Cooperatives",
        "Unit 5: Agricultural Marketing in AP; Strategies, Schemes & Programmes for Agriculture & Allied Sectors (Horticulture, Animal Husbandry, Fisheries, Forests)",
        "Unit 5: Growth and Structure of Industries in AP, Recent AP Industrial Development Policy, Single Window Mechanism",
        "Unit 5: Industrial Incentives, MSMEs, and Industrial Corridors in Andhra Pradesh",
        "Unit 5: Structure and Growth of Services Sector in Andhra Pradesh",
        "Unit 5: Information Technology, Electronics and Communications in Andhra Pradesh, and Recent AP IT Policy",
        "Integrated AP Economy Synthesis: GSDP, State Public Finance, Agriculture-Industry-Services linkages in AP",
    ],
    "Science and Technology": [
        "Unit 1: National S&T Policy, Recent Science, Technology and Innovation Policy, National Strategies & Missions, Emerging Technology Frontiers",
        "Unit 1: Space Technology — Launch Vehicles of India, Recent Indian Satellite Launches & applications, Indian Space Science Missions",
        "Unit 1: Defence Technology — DRDO Structure, Vision & Mission, Technologies Developed by DRDO, Integrated Guided Missile Development Programme (IGMDP)",
        "Unit 1: ICT — National Policy on IT, Digital India Mission (Initiatives & Impact), E-Governance Programmes, Cyber Security & National Cyber Security Policy",
        "Unit 1: Nuclear Technology — Indian Nuclear Reactors and Nuclear Power Plants, Applications of Radioisotopes, India's Nuclear Programme",
        "Unit 2: Energy Management — Policy and Projections, Installed Energy Capacities and Demand in India, National Energy Policy",
        "Unit 2: National Policy on Biofuels, Bharat Stage Norms, and Non-Renewable Energy sources & capacities in India",
        "Unit 2: Renewable Energy in India — Sources, Installed Capacities, New Initiatives, Recent Programmes, Schemes and Achievements",
        "Unit 5 (Health): Recent Trends in Disease Burden, Epidemic and Pandemic Challenges in India",
        "Unit 5 (Health): Preparedness and Response — Healthcare Delivery and Outcomes in India, Recent Public Health Initiatives and Programmes",
    ],
    "Environment and Ecology": [
        "Unit 3: Ecology and Ecosystem — Basic concepts of Ecology, Ecosystem Components and Types",
        "Unit 3: Biodiversity — Meaning, Components, Biodiversity Hotspots, Loss of Biodiversity, Conservation Methods, Recent Plans, Targets, Conventions & Protocols",
        "Unit 3: Wildlife Conservation — CITES and Endangered Species with reference to India, Biosphere Reserves, Indian Wildlife Conservation efforts, projects & acts",
        "Unit 4: Solid Waste — Solid Wastes and their Classification, Methods of Disposal and Management of Solid Wastes in India",
        "Unit 4: Environmental Pollution — Types, Sources and Impacts; Pollution Control, Regulation & Alternatives (recent projects, acts & initiatives)",
        "Unit 4: Impact of Transgenics on Environment and their Regulation, Eco-Friendly Technologies in Agriculture, Bioremediation (Types & Scope in India)",
        "Unit 5: Environment Challenges — Global Warming, Climate Change, Acid Rain, Ozone Layer Depletion, Ocean Acidification",
        "Unit 5: Environmental Initiatives — Recent International Initiatives, Protocols, Conventions to tackle Climate Change (India's Participation & Role)",
        "Unit 5: Sustainable Development — Meaning, Nature, Scope, Components and Goals of Sustainable Development",
        "Integrated Environment & Ecology Synthesis: Biodiversity acts, pollution control, climate protocols, and sustainable development",
    ],
    "Prelims Full-Length Mock": [
        "Ancient History: Indus Valley Civilization, Vedic Age, Buddhism & Jainism",
        "Ancient History: Mauryan Empire, Gupta Empire & Harshavardhana (Admin, Society, Art, Literature)",
        "Medieval History (BASIC level only): Chola Admin, Delhi Sultanate, Mughal Empire, Bhakti-Sufi, Shivaji & Advent of Europeans",
        "Modern History: 1857 Revolt, British Power Consolidation, Administrative/Social Reforms (19th-20th c.)",
        "Modern History: Indian National Movement (1885-1947) & Post-Independence Consolidation and Reorganization",
        "General & Physical Geography: Solar System, Earth Interior, Landforms, Atmosphere, Oceans, India & AP Physical/Drainage/Soils/Hazards",
        "Economic & Human Geography (India): Resources, Agriculture, Industries, Transport, Demographics, Urbanization, Tribal/Linguistic groups",
        "Economic & Human Geography (Andhra Pradesh): AP Resources, Agriculture, Industries, Transport, Demographics & Tribes",
        "Indian Society: Structure (Family, Marriage, Kinship, Caste, Tribe, Ethnicity, Religion, Women) & Social Issues",
        "Indian Society: Welfare Mechanisms, Public Policies & Constitutional/Statutory Provisions (SC, ST, Minorities, BCs, Women, Disabled, Children)",
    ],
}

OUT_OF_SYLLABUS_EXCLUSIONS = {
    "Ancient Indian History": "Do NOT include Stone Age/Chalcolithic trivia outside IVC, Sangam/South Indian dynasties, Post-Mauryan foreign invasions in isolation, Medieval rulers, or World History.",
    "Medieval Indian History (Basic)": "Keep strictly at BASIC foundational level. Do NOT include obscure court chroniclers, minor Deccan sultanate battles, or deep revenue micro-trivia.",
    "Modern Indian History": "Do NOT include World History, pre-1757 Mughal politics, or post-1960s current affairs.",
    "Indian Geography": "Focus on General/Physical, India Physical/Economic/Human Geography. Do NOT include Current Affairs or AP-specific district trivia here.",
    "AP Geography": "Focus strictly on Andhra Pradesh Physical, Economic, and Human Geography (26-district AP). Do NOT include Telangana-only projects/districts unless comparing shared river basins.",
    "Indian Society": "Focus strictly on Structure, Social Issues, and Welfare Mechanisms. Do NOT include unrelated Polity articles or current affairs schemes outside social welfare.",
}


def normalize_text(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def fetch_existing_questions(subject: str) -> list[dict]:
    encoded = urllib.parse.quote(subject, safe="")
    url = f"{SUPABASE_URL}/rest/v1/questions?subject=eq.{encoded}&select=question_text,topic&order=created_at.desc&limit=1000"
    req = urllib.request.Request(
        url,
        headers={
            "apikey": SUPABASE_KEY,
            "Authorization": f"Bearer {SUPABASE_KEY}",
        },
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as exc:
        print(f"Warning: could not fetch existing questions for dedup ({exc})")
        return []


def is_duplicate(candidate_text: str, seen_normalized: list[str]) -> bool:
    cand_norm = normalize_text(candidate_text)
    if not cand_norm:
        return True
    cand_head = cand_norm[:140]
    for prev in seen_normalized:
        if cand_head == prev[:140]:
            return True
        if difflib.SequenceMatcher(None, cand_norm[:220], prev[:220]).ratio() >= 0.68:
            return True
    return False


def pick_next_uncovered_unit(units: list[str], existing_rows: list[dict]) -> tuple[int, str]:
    counts = [0] * len(units)
    for row in existing_rows:
        t_norm = normalize_text(row.get("topic", "") or "")
        if not t_norm:
            continue
        best_idx = -1
        best_score = 0.0
        for idx, u in enumerate(units):
            u_prefix = f"unit {idx + 1}"
            if t_norm.startswith(u_prefix):
                best_idx = idx
                best_score = 1.0
                break
            score = difflib.SequenceMatcher(None, t_norm[:80], normalize_text(u)[:80]).ratio()
            if score > best_score:
                best_score = score
                best_idx = idx
        if best_idx >= 0 and best_score >= 0.45:
            counts[best_idx] += 1
    min_count = min(counts)
    chosen_idx = counts.index(min_count)
    return chosen_idx + 1, units[chosen_idx]


def discover_backup_models() -> list[str]:
    url = "https://generativelanguage.googleapis.com/v1beta/models"
    req = urllib.request.Request(
        url,
        headers={"x-goog-api-key": GEMINI_API_KEY, "User-Agent": "Mozilla/5.0"},
        method="GET",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    models = []
    for m in data.get("models", []):
        name = m.get("name", "").replace("models/", "")
        methods = m.get("supportedGenerationMethods", [])
        if "generateContent" in methods and name != PRIMARY_MODEL and ("flash" in name or "pro" in name):
            if "tts" not in name and "image" not in name and "audio" not in name:
                models.append(name)
    models.sort(key=lambda x: ("lite" in x, x), reverse=False)
    return models


def call_gemini_model(model: str, prompt: str) -> dict:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseMimeType": "application/json",
            "temperature": 0.75,
        },
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": GEMINI_API_KEY,
            "User-Agent": "Mozilla/5.0",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=180) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_questions_from_gemini(
    subject: str,
    focus_scope: str,
    unit_label: str,
    count: int,
    batch_num: int,
    total_batches: int,
    forbidden_snippets: list[str],
) -> list[dict]:
    global ACTIVE_MODEL
    basic_note = ""
    if "Medieval" in subject or "Medieval" in focus_scope:
        basic_note = "- IMPORTANT: Keep Medieval Indian History questions strictly at a BASIC foundational level (major dynasties, rulers, monuments, Bhakti/Sufi basics).\n"

    exclusion_note = OUT_OF_SYLLABUS_EXCLUSIONS.get(
        subject,
        "Stay 100% inside the official APPSC Group-II Notification No. 37/2026 syllabus for this subject. Exclude Current Affairs and Mental Ability.",
    )

    forbidden_block = ""
    if forbidden_snippets:
        sample = "\n".join(f"- {s[:110]}" for s in forbidden_snippets[-60:])
        forbidden_block = f"\nDO NOT REPEAT OR PARAPHRASE ANY OF THESE ALREADY-ASKED QUESTIONS:\n{sample}\n"

    prompt = f"""Generate {count} UNIQUE, Degree-standard APPSC Group-II (Notification No. 37/2026) multiple-choice questions strictly focused on this exact syllabus scope:
Subject: "{subject}"
Syllabus Focus ({unit_label}): "{focus_scope}"

STRICT SYLLABUS & QUALITY RULES:
1. Stay 100% INSIDE the Syllabus Focus above. {exclusion_note}
2. Every single one of the {count} questions MUST test a DIFFERENT sub-concept, ruler, article, committee, landform, or fact. Never ask two questions on the same ruler, inscription, or event.
3. At least 80% MUST be analytical/multi-statement questions:
   - "Consider the following statements: 1... 2... 3... Which of the statements given above is/are correct?"
   - "How many of the above pairs are correctly matched?"
   - "Assertion (A) and Reason (R)"
   - "Arrange the following in chronological order"
   - "Match List-I with List-II" (use unique, non-cliche items; DO NOT repeat overused textbook sets like Aihole/Hathigumpha/Junagadh/Allahabad Pillar unless directly required).
4. Include subtle conceptual traps in statements (e.g., swapping two rulers/committees, altering an administrative term, inverting cause-and-effect).
5. Format multi-statement questions with clean \\n line breaks before each numbered statement.
{basic_note}{forbidden_block}
Return ONLY a valid JSON array of {count} objects with these exact keys:
- "subject": "{subject}"
- "topic": "{unit_label}: <short 2-4 word sub-topic>"
- "difficulty": "Moderate" or "Hard" (use "Easy" for basic Medieval India)
- "question_text": full question text with \\n line breaks
- "option_a": string
- "option_b": string
- "option_c": string
- "option_d": string
- "correct_option": "A", "B", "C", or "D"
- "explanation": concise 2-sentence explanation clarifying why each statement is right or wrong
- "source": standard reference (e.g., "RS Sharma", "Bipan Chandra", "Laxmikanth", "Ramesh Singh", "NCERT", "Telugu Akademi")
"""

    data = None
    try:
        data = call_gemini_model(ACTIVE_MODEL, prompt)
    except Exception as primary_err:
        print(f"Model {ACTIVE_MODEL} unavailable ({primary_err}); waiting 15s and trying backup models...")
        time.sleep(15)
        for backup in discover_backup_models():
            try:
                data = call_gemini_model(backup, prompt)
                ACTIVE_MODEL = backup
                print(f"Switched active model to: {backup}")
                break
            except urllib.error.HTTPError as herr:
                if herr.code in (429, 503):
                    time.sleep(10)
                continue
            except Exception:
                continue
        if data is None:
            raise RuntimeError(f"All models failed for batch {batch_num}/{total_batches}: {primary_err}")

    raw_text = data["candidates"][0]["content"]["parts"][0]["text"]
    questions = json.loads(raw_text)

    cleaned = []
    for q in questions:
        correct = str(q.get("correct_option", "A")).strip().upper()[:1]
        if correct not in {"A", "B", "C", "D"}:
            correct = "A"
        diff = str(q.get("difficulty", "Moderate")).strip().title()
        if diff not in {"Easy", "Moderate", "Hard"}:
            diff = "Moderate"
        cleaned.append(
            {
                "subject": subject,
                "topic": str(q.get("topic", unit_label))[:120],
                "difficulty": diff,
                "question_text": str(q["question_text"]),
                "option_a": str(q["option_a"]),
                "option_b": str(q["option_b"]),
                "option_c": str(q["option_c"]),
                "option_d": str(q["option_d"]),
                "correct_option": correct,
                "explanation": str(q.get("explanation", "")),
                "source": str(q.get("source", "Standard Reference")),
            }
        )
    return cleaned


def insert_into_supabase(questions: list[dict]) -> None:
    if not questions:
        return
    url = f"{SUPABASE_URL}/rest/v1/questions"
    req = urllib.request.Request(
        url,
        data=json.dumps(questions).encode("utf-8"),
        headers={
            "apikey": SUPABASE_KEY,
            "Authorization": f"Bearer {SUPABASE_KEY}",
            "Content-Type": "application/json",
            "Prefer": "return=minimal",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            if resp.status not in (200, 201):
                raise RuntimeError(f"Supabase insert returned HTTP {resp.status}")
    except urllib.error.HTTPError as err:
        body = err.read().decode("utf-8", errors="replace")
        print(f"Supabase HTTP {err.code} response: {body}")
        raise


def main() -> None:
    now_ist = datetime.now(IST)
    subject = TARGET_SUBJECT if TARGET_SUBJECT in SUBJECT_BATCH_TOPICS else "Ancient Indian History"
    units = SUBJECT_BATCH_TOPICS[subject]

    existing_rows = fetch_existing_questions(subject)
    existing_texts = [r["question_text"] for r in existing_rows if r.get("question_text")]
    seen_normalized = [normalize_text(t) for t in existing_texts]
    forbidden_snippets = list(existing_texts)

    if CUSTOM_TOPIC:
        unit_label = "Custom Topic"
        focus_scope = CUSTOM_TOPIC
    elif TARGET_UNIT.startswith("Unit "):
        unit_idx = int(TARGET_UNIT.split()[1]) - 1
        unit_idx = max(0, min(unit_idx, len(units) - 1))
        unit_label = f"Unit {unit_idx + 1}"
        focus_scope = units[unit_idx]
    elif TARGET_UNIT == "All Units (Mixed 25 Qs)":
        unit_label = "All Units"
        focus_scope = " | ".join(units)
    else:
        u_num, u_text = pick_next_uncovered_unit(units, existing_rows)
        unit_label = f"Unit {u_num}"
        focus_scope = u_text

    # Generate 25 questions in 2 resilient batches (13 + 12)
    batch_sizes = [13, 12]
    total_batches = len(batch_sizes)
    total_inserted = 0

    print(f"[{now_ist.isoformat()}] Generating 25 syllabus-locked questions for: {subject} -> {unit_label}")
    print(f"Syllabus scope: {focus_scope}")
    print(f"Existing questions checked for dedup: {len(existing_texts)}")

    for idx, count in enumerate(batch_sizes, start=1):
        succeeded = False
        for attempt in (1, 2, 3):
            try:
                raw_batch = fetch_questions_from_gemini(
                    subject=subject,
                    focus_scope=focus_scope,
                    unit_label=unit_label,
                    count=count,
                    batch_num=idx,
                    total_batches=total_batches,
                    forbidden_snippets=forbidden_snippets,
                )
                unique_batch = []
                for q in raw_batch:
                    if not is_duplicate(q["question_text"], seen_normalized):
                        seen_normalized.append(normalize_text(q["question_text"]))
                        forbidden_snippets.append(q["question_text"])
                        unique_batch.append(q)
                    else:
                        print(f"Filtered duplicate question in batch {idx}: {q['question_text'][:80]}...")

                insert_into_supabase(unique_batch)
                total_inserted += len(unique_batch)
                print(f"Batch {idx}/{total_batches}: inserted {len(unique_batch)} unique questions (total={total_inserted}).")
                succeeded = True
                if idx < total_batches:
                    time.sleep(10)
                break
            except Exception as exc:
                print(f"Batch {idx} attempt {attempt} failed: {exc}")
                if attempt < 3:
                    wait_sec = 60 if ("429" in str(exc) or "503" in str(exc)) else 20
                    print(f"Waiting {wait_sec}s before retry...")
                    time.sleep(wait_sec)
        if not succeeded:
            print(f"Skipping batch {idx} after 3 attempts.")

    if total_inserted == 0:
        raise RuntimeError("No questions could be generated due to Gemini API outage.")
    print(f"Done! Inserted {total_inserted} unique {subject} ({unit_label}) questions into Supabase.")


if __name__ == "__main__":
    main()
