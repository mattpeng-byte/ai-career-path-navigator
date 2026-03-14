import os, json, re, datetime
import httpx
from flask import Flask, render_template, request, jsonify, Response, stream_with_context, session, redirect, url_for
from flask_socketio import SocketIO, emit, join_room, leave_room
from werkzeug.security import generate_password_hash, check_password_hash
from database import get_db, init_db, row_to_dict, rows_to_list

try:
    from dotenv import load_dotenv
    _env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.env')
    load_dotenv(_env_path, override=True)
except ImportError:
    pass

APP_MODE = os.environ.get('APP_MODE', '')  # 'seeker' | 'company' | ''

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'dev-secret-key-2024')
# Different cookie names so both portals can be open in the same browser simultaneously
if APP_MODE == 'company':
    app.config['SESSION_COOKIE_NAME'] = 'company_session'
else:
    app.config['SESSION_COOKIE_NAME'] = 'seeker_session'
socketio = SocketIO(app, cors_allowed_origins="*")

init_db()

ANTHROPIC_API_URL = "https://api.anthropic.com/v1/messages"
ANTHROPIC_VERSION = "2023-06-01"

# ── Factor weights ─────────────────────────────────────────────────────────────
FACTOR_WEIGHTS = {
    "salary":            {"label": "薪資待遇",     "weight": 0.95},
    "work_life_balance": {"label": "工作生活平衡", "weight": 0.81},
    "career_growth":     {"label": "職業發展機會", "weight": 0.76},
    "job_satisfaction":  {"label": "工作滿意度",   "weight": 0.70},
    "mental_health":     {"label": "心理健康支持", "weight": 0.69},
}

# ── Market data ────────────────────────────────────────────────────────────────
MARKET_DATA = {
    "stocks": [
        {"symbol": "2330", "name": "台積電 TSMC",        "sector": "半導體",       "change": "+12.3%", "signal": "buy",   "job_growth": "高", "roles": ["IC設計工程師", "AI晶片架構師", "製程整合工程師"]},
        {"symbol": "2317", "name": "鴻海 Foxconn",        "sector": "AI伺服器/EMS", "change": "+15.6%", "signal": "buy",   "job_growth": "高", "roles": ["AI系統工程師", "伺服器硬體工程師", "供應鏈管理"]},
        {"symbol": "2454", "name": "聯發科 MediaTek",     "sector": "IC設計",       "change": "+8.7%",  "signal": "buy",   "job_growth": "高", "roles": ["軟體工程師", "演算法工程師", "通訊協議工程師"]},
        {"symbol": "6488", "name": "環球晶 GlobalWafers", "sector": "半導體材料",   "change": "+5.2%",  "signal": "hold",  "job_growth": "中", "roles": ["材料工程師", "品管工程師", "製程工程師"]},
        {"symbol": "3711", "name": "日月光 ASE",          "sector": "封裝測試",     "change": "+3.1%",  "signal": "hold",  "job_growth": "中", "roles": ["測試工程師", "封裝工程師", "可靠度工程師"]},
        {"symbol": "2308", "name": "台達電 Delta",        "sector": "電源/工業",    "change": "-1.2%",  "signal": "watch", "job_growth": "低", "roles": ["電力工程師", "自動化工程師", "IoT工程師"]},
    ],
    "market_sentiment": "台灣科技股整體偏多，AI 相關產業持續強勢，半導體供應鏈受惠於 AI 伺服器需求爆發，預估 2025 下半年 AI 伺服器出貨量較去年同期成長逾 80%。",
    "top_growth_sectors": ["AI/雲端運算", "先進半導體封裝", "電動車供應鏈", "機器人自動化"],
    "chart_data": {
        "labels": ["2024 Q1", "2024 Q2", "2024 Q3", "2024 Q4", "2025 Q1"],
        "datasets": {
            "AI/雲端運算": [100, 118, 135, 148, 172],
            "半導體":      [100, 108, 115, 125, 141],
            "傳統製造":    [100,  98, 102,  99, 103],
        }
    }
}

# ── International skill data ───────────────────────────────────────────────────
INTL_SKILLS = {
    "軟體工程師": {
        "taiwan": {"avg_salary": "NT$70,000–100,000/月", "top_skills": ["Java", "Python", "React", "MySQL", "Git"], "demand": "高"},
        "usa":    {"avg_salary": "USD$120,000–160,000/年","top_skills": ["Python", "TypeScript", "AWS", "Kubernetes", "System Design"], "demand": "非常高"},
        "eu":     {"avg_salary": "EUR€60,000–90,000/年",  "top_skills": ["Python", "Java", "Docker", "CI/CD", "GDPR Compliance"], "demand": "高"},
        "skill_gaps": ["Cloud Architecture", "Kubernetes", "System Design", "分散式系統"],
        "tip": "建議取得 AWS/GCP 認證並熟悉微服務架構，可使薪資提升 25–40%。"
    },
    "資料科學家": {
        "taiwan": {"avg_salary": "NT$80,000–120,000/月", "top_skills": ["Python", "SQL", "Tableau", "統計分析", "Scikit-learn"], "demand": "高"},
        "usa":    {"avg_salary": "USD$130,000–180,000/年","top_skills": ["Python", "MLOps", "LLM Fine-tuning", "Spark", "Causal Inference"], "demand": "非常高"},
        "eu":     {"avg_salary": "EUR€65,000–95,000/年",  "top_skills": ["Python", "R", "PyTorch", "Privacy ML", "A/B Testing"], "demand": "高"},
        "skill_gaps": ["MLOps", "LLM微調", "因果推斷", "Spark大數據"],
        "tip": "MLOps 和大型語言模型微調是國際市場最搶手技能，具備此技能者薪資溢價達 35%。"
    },
    "產品經理": {
        "taiwan": {"avg_salary": "NT$70,000–110,000/月", "top_skills": ["需求分析", "Jira", "SQL基礎", "UX研究", "Roadmap"], "demand": "中"},
        "usa":    {"avg_salary": "USD$140,000–190,000/年","top_skills": ["A/B Testing", "SQL進階", "AI產品策略", "OKR", "Growth Hacking"], "demand": "高"},
        "eu":     {"avg_salary": "EUR€70,000–100,000/年", "top_skills": ["Agile", "Data Analytics", "B2B SaaS", "Localisation"], "demand": "中"},
        "skill_gaps": ["A/B Testing", "Growth Hacking", "AI產品策略", "進階數據分析"],
        "tip": "AI 產品策略和數據驅動決策能力是國際 PM 核心競爭力，建議取得 Google Analytics 認證。"
    },
    "UI/UX設計師": {
        "taiwan": {"avg_salary": "NT$55,000–85,000/月", "top_skills": ["Figma", "Sketch", "用戶研究", "Prototyping", "Adobe XD"], "demand": "中"},
        "usa":    {"avg_salary": "USD$100,000–140,000/年","top_skills": ["Figma", "Design Systems", "AI輔助設計", "可及性設計", "Design Ops"], "demand": "高"},
        "eu":     {"avg_salary": "EUR€50,000–80,000/年",  "top_skills": ["Figma", "Service Design", "Motion Design", "WCAG 2.1"], "demand": "中"},
        "skill_gaps": ["AI輔助設計工具", "Design Systems", "Design Ops", "可及性設計(WCAG)"],
        "tip": "掌握 AI 設計工具（Midjourney、Adobe Firefly）和 Design Systems 思維是國際接軌關鍵。"
    },
}

# ── Career trend big data ──────────────────────────────────────────────────────
CAREER_TREND_DATA = {
    "trends": [
        {"role": "AI工程師",    "demand_score": 98, "yoy_growth": "+45%", "avg_salary": "NT$120,000–180,000", "top_skills": ["Python", "PyTorch", "LLM", "MLOps"],          "hot": 3},
        {"role": "雲端架構師",  "demand_score": 92, "yoy_growth": "+32%", "avg_salary": "NT$110,000–160,000", "top_skills": ["AWS", "Kubernetes", "Terraform", "DevOps"],   "hot": 3},
        {"role": "資安工程師",  "demand_score": 88, "yoy_growth": "+28%", "avg_salary": "NT$90,000–140,000",  "top_skills": ["SIEM", "零信任架構", "滲透測試", "合規"],      "hot": 2},
        {"role": "資料工程師",  "demand_score": 85, "yoy_growth": "+25%", "avg_salary": "NT$85,000–130,000",  "top_skills": ["Spark", "Kafka", "dbt", "Airflow"],           "hot": 2},
        {"role": "全端工程師",  "demand_score": 82, "yoy_growth": "+18%", "avg_salary": "NT$75,000–120,000",  "top_skills": ["React", "Node.js", "TypeScript", "PostgreSQL"],"hot": 2},
        {"role": "產品經理",    "demand_score": 76, "yoy_growth": "+15%", "avg_salary": "NT$80,000–130,000",  "top_skills": ["數據分析", "A/B Testing", "AI產品", "OKR"],    "hot": 1},
        {"role": "UI/UX設計師", "demand_score": 72, "yoy_growth": "+12%", "avg_salary": "NT$60,000–100,000",  "top_skills": ["Figma", "Design Systems", "用戶研究", "AI工具"],"hot": 1},
        {"role": "DevOps工程師","demand_score": 89, "yoy_growth": "+30%", "avg_salary": "NT$90,000–145,000",  "top_skills": ["Kubernetes", "CI/CD", "Terraform", "監控"],    "hot": 3},
    ],
    "skill_demand": {
        "Python":     95, "React":      82, "AWS":        88, "Kubernetes":  85,
        "TypeScript": 78, "Docker":     83, "SQL":        76, "PyTorch":     90,
        "Node.js":    74, "Figma":      70, "Terraform":  79, "MLOps":       92,
    }
}

# ── Auth helper ────────────────────────────────────────────────────────────────
def current_user():
    uid = session.get('user_id')
    if not uid:
        return None
    db = get_db()
    user = row_to_dict(db.execute('SELECT * FROM users WHERE id=?', (uid,)).fetchone())
    db.close()
    return user

# ── Page routes ────────────────────────────────────────────────────────────────
@app.route('/')
def landing():
    user = current_user()
    if user:
        return redirect(url_for('company_portal') if user['role'] == 'company' else url_for('seeker_portal'))
    if APP_MODE == 'seeker':
        return redirect(url_for('seeker_login'))
    if APP_MODE == 'company':
        return redirect(url_for('company_login'))
    return render_template('landing.html')

@app.route('/seeker')
def seeker_portal():
    user = current_user()
    user_json = json.dumps({k: v for k, v in user.items() if k != 'password'} if user else None)
    return render_template('index.html', api_ready=True,
                           factor_weights=json.dumps(FACTOR_WEIGHTS),
                           user_json=user_json)

@app.route('/company')
def company_portal():
    user = current_user()
    if not user or user['role'] != 'company':
        return redirect(url_for('landing'))
    user_json = json.dumps({k: v for k, v in user.items() if k != 'password'})
    return render_template('company.html', user_json=user_json)

@app.route('/login/seeker')
def seeker_login():
    user = current_user()
    if user:
        return redirect(url_for('company_portal') if user['role'] == 'company' else url_for('seeker_portal'))
    return render_template('auth.html', role='seeker', color='blue', role_label='求職者', role_icon='fa-user-tie')

@app.route('/login/company')
def company_login():
    user = current_user()
    if user:
        return redirect(url_for('company_portal') if user['role'] == 'company' else url_for('seeker_portal'))
    return render_template('auth.html', role='company', color='green', role_label='企業主', role_icon='fa-building-user')

# ── Auth API ───────────────────────────────────────────────────────────────────
@app.route('/api/auth/register', methods=['POST'])
def register():
    data = request.json or {}
    name     = data.get('name', '').strip()
    email    = data.get('email', '').strip().lower()
    password = data.get('password', '')
    role     = data.get('role', 'seeker')
    if not name or not email or not password:
        return jsonify({'error': '請填寫所有必填欄位'}), 400
    if role not in ('seeker', 'company'):
        return jsonify({'error': '無效角色'}), 400
    db = get_db()
    try:
        db.execute('INSERT INTO users (name,email,password,role) VALUES (?,?,?,?)',
                   (name, email, generate_password_hash(password), role))
        db.commit()
        uid = db.execute('SELECT id FROM users WHERE email=?', (email,)).fetchone()[0]
        if role == 'company':
            db.execute('INSERT INTO company_profiles (user_id, company_name) VALUES (?,?)', (uid, name))
        else:
            db.execute('INSERT INTO seeker_profiles (user_id) VALUES (?)', (uid,))
        db.commit()
        session['user_id'] = uid
        return jsonify({'success': True, 'role': role})
    except Exception as e:
        db.rollback()
        if 'UNIQUE' in str(e):
            return jsonify({'error': '此信箱已被使用'}), 400
        return jsonify({'error': str(e)}), 500
    finally:
        db.close()

@app.route('/api/auth/login', methods=['POST'])
def login():
    data  = request.json or {}
    email = data.get('email', '').strip().lower()
    pwd   = data.get('password', '')
    db    = get_db()
    user  = row_to_dict(db.execute('SELECT * FROM users WHERE email=?', (email,)).fetchone())
    db.close()
    if not user or not check_password_hash(user['password'], pwd):
        return jsonify({'error': '信箱或密碼錯誤'}), 401
    session['user_id'] = user['id']
    return jsonify({'success': True, 'role': user['role']})

@app.route('/api/auth/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({'success': True})

@app.route('/api/auth/me')
def me():
    user = current_user()
    if not user:
        return jsonify({'user': None})
    return jsonify({'user': {k: v for k, v in user.items() if k != 'password'}})

# ── Jobs API ───────────────────────────────────────────────────────────────────
@app.route('/api/jobs', methods=['GET'])
def list_jobs():
    db   = get_db()
    jobs = rows_to_list(db.execute('''
        SELECT j.*, u.name as company_display_name,
               cp.industry, cp.location as company_location, cp.size as company_size
        FROM job_listings j
        JOIN users u ON j.company_id = u.id
        LEFT JOIN company_profiles cp ON j.company_id = cp.user_id
        WHERE j.status = 'active'
        ORDER BY j.created_at DESC
    ''').fetchall())
    db.close()
    return jsonify(jobs)

@app.route('/api/jobs', methods=['POST'])
def create_job():
    user = current_user()
    if not user or user['role'] != 'company':
        return jsonify({'error': '未授權'}), 401
    data = request.json or {}
    db   = get_db()
    db.execute('''INSERT INTO job_listings
        (company_id,title,description,requirements,salary_min,salary_max,location,job_type,status)
        VALUES (?,?,?,?,?,?,?,?,?)''',
        (user['id'], data.get('title',''), data.get('description',''),
         data.get('requirements',''), int(data.get('salary_min',0)), int(data.get('salary_max',0)),
         data.get('location','台北市'), data.get('job_type','full-time'), data.get('status','active')))
    db.commit()
    job_id = db.execute('SELECT last_insert_rowid()').fetchone()[0]
    db.close()
    return jsonify({'success': True, 'id': job_id})

@app.route('/api/jobs/<int:job_id>', methods=['PUT'])
def update_job(job_id):
    user = current_user()
    if not user or user['role'] != 'company':
        return jsonify({'error': '未授權'}), 401
    data = request.json or {}
    db   = get_db()
    job  = row_to_dict(db.execute('SELECT * FROM job_listings WHERE id=? AND company_id=?',
                                   (job_id, user['id'])).fetchone())
    if not job:
        db.close()
        return jsonify({'error': '職缺不存在'}), 404
    db.execute('''UPDATE job_listings SET
        title=?,description=?,requirements=?,salary_min=?,salary_max=?,
        location=?,job_type=?,status=? WHERE id=?''',
        (data.get('title', job['title']), data.get('description', job['description']),
         data.get('requirements', job['requirements']),
         int(data.get('salary_min', job['salary_min'])), int(data.get('salary_max', job['salary_max'])),
         data.get('location', job['location']), data.get('job_type', job['job_type']),
         data.get('status', job['status']), job_id))
    db.commit()
    db.close()
    return jsonify({'success': True})

@app.route('/api/jobs/<int:job_id>', methods=['DELETE'])
def delete_job(job_id):
    user = current_user()
    if not user or user['role'] != 'company':
        return jsonify({'error': '未授權'}), 401
    db = get_db()
    db.execute('DELETE FROM job_listings WHERE id=? AND company_id=?', (job_id, user['id']))
    db.commit()
    db.close()
    return jsonify({'success': True})

@app.route('/api/company/jobs')
def company_jobs():
    user = current_user()
    if not user or user['role'] != 'company':
        return jsonify({'error': '未授權'}), 401
    db   = get_db()
    jobs = rows_to_list(db.execute('''
        SELECT j.*,
               COUNT(a.id) as application_count,
               SUM(CASE WHEN a.status='pending' THEN 1 ELSE 0 END) as pending_count
        FROM job_listings j
        LEFT JOIN applications a ON j.id = a.job_id
        WHERE j.company_id = ?
        GROUP BY j.id
        ORDER BY j.created_at DESC
    ''', (user['id'],)).fetchall())
    db.close()
    return jsonify(jobs)

# ── Applications API ───────────────────────────────────────────────────────────
@app.route('/api/apply', methods=['POST'])
def apply_job():
    user = current_user()
    if not user or user['role'] != 'seeker':
        return jsonify({'error': '請先登入求職者帳號'}), 401
    data         = request.json or {}
    job_id       = data.get('job_id')
    cover_letter = data.get('cover_letter', '')
    db = get_db()
    try:
        db.execute('INSERT INTO applications (job_id,seeker_id,cover_letter) VALUES (?,?,?)',
                   (job_id, user['id'], cover_letter))
        db.commit()
        job = row_to_dict(db.execute('SELECT * FROM job_listings WHERE id=?', (job_id,)).fetchone())
        if job:
            socketio.emit('new_application', {
                'job_id': job_id, 'job_title': job['title'], 'seeker_name': user['name']
            }, room=f"user_{job['company_id']}")
        return jsonify({'success': True})
    except Exception as e:
        db.rollback()
        if 'UNIQUE' in str(e):
            return jsonify({'error': '您已應徵過此職缺'}), 400
        return jsonify({'error': str(e)}), 500
    finally:
        db.close()

@app.route('/api/my-applications')
def my_applications():
    user = current_user()
    if not user or user['role'] != 'seeker':
        return jsonify({'error': '未授權'}), 401
    db   = get_db()
    apps = rows_to_list(db.execute('''
        SELECT a.*, j.title as job_title, j.location, j.salary_min, j.salary_max, j.job_type,
               u.name as company_name, cp.industry
        FROM applications a
        JOIN job_listings j ON a.job_id = j.id
        JOIN users u ON j.company_id = u.id
        LEFT JOIN company_profiles cp ON j.company_id = cp.user_id
        WHERE a.seeker_id = ?
        ORDER BY a.applied_at DESC
    ''', (user['id'],)).fetchall())
    db.close()
    return jsonify(apps)

@app.route('/api/company/applications')
def company_applications():
    user = current_user()
    if not user or user['role'] != 'company':
        return jsonify({'error': '未授權'}), 401
    db   = get_db()
    apps = rows_to_list(db.execute('''
        SELECT a.*, j.title as job_title, u.name as seeker_name, u.email as seeker_email,
               sp.title as seeker_title, sp.skills, sp.experience_years,
               sp.education, sp.expected_salary, sp.resume_summary
        FROM applications a
        JOIN job_listings j ON a.job_id = j.id
        JOIN users u ON a.seeker_id = u.id
        LEFT JOIN seeker_profiles sp ON a.seeker_id = sp.user_id
        WHERE j.company_id = ?
        ORDER BY a.applied_at DESC
    ''', (user['id'],)).fetchall())
    db.close()
    return jsonify(apps)

@app.route('/api/applications/<int:app_id>/status', methods=['PUT'])
def update_app_status(app_id):
    user   = current_user()
    if not user or user['role'] != 'company':
        return jsonify({'error': '未授權'}), 401
    data   = request.json or {}
    status = data.get('status')
    db     = get_db()
    row    = row_to_dict(db.execute('''
        SELECT a.seeker_id FROM applications a
        JOIN job_listings j ON a.job_id = j.id
        WHERE a.id=? AND j.company_id=?
    ''', (app_id, user['id'])).fetchone())
    if not row:
        db.close()
        return jsonify({'error': '記錄不存在'}), 404
    db.execute('UPDATE applications SET status=? WHERE id=?', (status, app_id))
    db.commit()
    labels = {'pending':'待審核','viewed':'已查看','interview':'邀請面試','rejected':'不適合','accepted':'錄取'}
    socketio.emit('application_status_update', {
        'app_id': app_id, 'status': status, 'label': labels.get(status, status)
    }, room=f"user_{row['seeker_id']}")
    db.close()
    return jsonify({'success': True})

# ── Messages API ───────────────────────────────────────────────────────────────
@app.route('/api/messages/conversations')
def get_conversations():
    user = current_user()
    if not user:
        return jsonify({'error': '未授權'}), 401
    uid = user['id']
    db  = get_db()
    partners = db.execute('''
        SELECT DISTINCT CASE WHEN sender_id=? THEN receiver_id ELSE sender_id END as other_id
        FROM messages WHERE sender_id=? OR receiver_id=?
    ''', (uid, uid, uid)).fetchall()
    convos = []
    for p in partners:
        oid   = p[0]
        other = row_to_dict(db.execute('SELECT id, name, role FROM users WHERE id=?', (oid,)).fetchone())
        last  = row_to_dict(db.execute('''
            SELECT content, created_at FROM messages
            WHERE (sender_id=? AND receiver_id=?) OR (sender_id=? AND receiver_id=?)
            ORDER BY created_at DESC LIMIT 1
        ''', (uid, oid, oid, uid)).fetchone())
        unread = db.execute('''
            SELECT COUNT(*) FROM messages WHERE sender_id=? AND receiver_id=? AND is_read=0
        ''', (oid, uid)).fetchone()[0]
        if other and last:
            convos.append({
                'other_id': oid, 'other_name': other['name'], 'other_role': other['role'],
                'last_message': last['content'], 'last_time': last['created_at'],
                'unread_count': unread
            })
    convos.sort(key=lambda x: x['last_time'], reverse=True)
    db.close()
    return jsonify(convos)

@app.route('/api/messages/<int:other_id>')
def get_messages(other_id):
    user = current_user()
    if not user:
        return jsonify({'error': '未授權'}), 401
    uid  = user['id']
    db   = get_db()
    msgs = rows_to_list(db.execute('''
        SELECT m.*, u.name as sender_name
        FROM messages m JOIN users u ON m.sender_id = u.id
        WHERE (m.sender_id=? AND m.receiver_id=?) OR (m.sender_id=? AND m.receiver_id=?)
        ORDER BY m.created_at ASC
    ''', (uid, other_id, other_id, uid)).fetchall())
    db.execute('UPDATE messages SET is_read=1 WHERE receiver_id=? AND sender_id=?', (uid, other_id))
    db.commit()
    db.close()
    # notify sender their messages were read
    socketio.emit('messages_read', {'reader_id': uid}, room=f"user_{other_id}")
    return jsonify(msgs)

# ── Profile APIs ───────────────────────────────────────────────────────────────
@app.route('/api/profile/seeker', methods=['GET', 'PUT'])
def seeker_profile_api():
    user = current_user()
    if not user or user['role'] != 'seeker':
        return jsonify({'error': '未授權'}), 401
    db = get_db()
    if request.method == 'GET':
        p = row_to_dict(db.execute('SELECT * FROM seeker_profiles WHERE user_id=?', (user['id'],)).fetchone())
        db.close()
        return jsonify(p or {})
    data = request.json or {}
    db.execute('''UPDATE seeker_profiles SET
        title=?,skills=?,experience_years=?,education=?,expected_salary=?,resume_summary=?
        WHERE user_id=?''',
        (data.get('title',''), json.dumps(data.get('skills',[])),
         data.get('experience_years',0), data.get('education',''),
         data.get('expected_salary',''), data.get('resume_summary',''), user['id']))
    db.commit()
    db.close()
    return jsonify({'success': True})

@app.route('/api/profile/company', methods=['GET', 'PUT'])
def company_profile_api():
    user = current_user()
    if not user or user['role'] != 'company':
        return jsonify({'error': '未授權'}), 401
    db = get_db()
    if request.method == 'GET':
        p = row_to_dict(db.execute('SELECT * FROM company_profiles WHERE user_id=?', (user['id'],)).fetchone())
        db.close()
        return jsonify(p or {})
    data = request.json or {}
    db.execute('''UPDATE company_profiles SET
        company_name=?,industry=?,description=?,location=?,size=?,website=?
        WHERE user_id=?''',
        (data.get('company_name',''), data.get('industry',''), data.get('description',''),
         data.get('location',''), data.get('size',''), data.get('website',''), user['id']))
    db.commit()
    db.close()
    return jsonify({'success': True})

# ── Career trends & existing APIs ─────────────────────────────────────────────
@app.route('/api/career-trends')
def career_trends():
    return jsonify(CAREER_TREND_DATA)

@app.route('/api/market-data')
def market_data():
    return jsonify(MARKET_DATA)

@app.route('/api/international-skills')
def international_skills():
    return jsonify(INTL_SKILLS)

# ── AI Analyze (streaming) ─────────────────────────────────────────────────────
def extract_json(text):
    text  = re.sub(r"```(?:json)?\s*", "", text)
    text  = re.sub(r"```", "", text)
    start = text.find("{")
    end   = text.rfind("}") + 1
    if start >= 0 and end > start:
        try:
            return json.loads(text[start:end])
        except Exception:
            pass
    return None

@app.route('/api/analyze', methods=['POST'])
def analyze():
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        return jsonify({"error": "請設定 ANTHROPIC_API_KEY 環境變數"}), 500

    body    = request.json or {}
    mode    = body.get("mode", "switcher")
    urgent  = body.get("urgent", False)
    profile = body.get("profile", {})

    mode_label   = "跳槽者模式（在職者尋求更好機會，強調薪資提升和工作平衡）" if mode == "switcher" else "待業者模式（失業者或新鮮人，聚焦快速入職和基礎技能建構）"
    urgent_label = "迫切尋找工作（優先穩定、快速入職）" if urgent else "非迫切（可探索長期發展和理想職位）"

    system = """你是台灣頂尖AI職業顧問，整合勞動市場統計、產業趨勢和個人化NLP分析。
依以下求職因素權重（Robert Walters 2025/2026 + Manpower 報告）給分：
- salary (薪資): 0.95  - work_life_balance (工作生活平衡): 0.81
- career_growth (職業發展): 0.76  - job_satisfaction (工作滿意度): 0.70  - mental_health (心理健康支持): 0.69

請以 JSON 回覆（不加 markdown 包裝），結構如下：
{
  "career_recommendations": [
    {
      "title": "職位名稱",
      "industry": "產業",
      "match_score": 88,
      "salary_range": "NT$80,000–120,000/月",
      "factor_scores": {"salary":85,"work_life_balance":70,"career_growth":90,"job_satisfaction":80,"mental_health":65},
      "reason": "推薦理由（2–3句）",
      "risk_level": "低",
      "time_to_hire": "1–2 個月",
      "key_companies": ["公司A","公司B","公司C"]
    }
  ],
  "learning_path": [
    {
      "phase": 1,
      "title": "階段名稱",
      "duration": "1–2 個月",
      "skills": ["技能1","技能2"],
      "resources": ["資源/課程1","資源/課程2"],
      "priority": "高"
    }
  ],
  "transition_strategy": "具體轉職策略（3–5句）",
  "risk_assessment": {
    "overall_risk": "低",
    "risk_factors": ["風險1","風險2"],
    "mitigation": "風險緩解建議"
  },
  "ai_trend_insights": "AI 趨勢與市場洞察（2–3句）",
  "taiwan_market_analysis": "台灣就業市場分析（2–3句）",
  "action_plan": [
    {"week": "第 1–2 週", "actions": ["行動1","行動2"]},
    {"week": "第 3–4 週", "actions": ["行動1","行動2"]},
    {"week": "第 5–8 週", "actions": ["行動1","行動2"]},
    {"week": "第 2–3 個月", "actions": ["行動1","行動2"]}
  ]
}"""

    user_msg = f"""求職者資料：
模式：{mode_label}
迫切度：{urgent_label}
目前職位/背景：{profile.get("current_role","未填")}
目標職位/興趣：{profile.get("target_role","未填")}
技能清單：{profile.get("skills","未填")}
教育程度：{profile.get("education","未填")}
工作年資：{profile.get("experience_years","未填")} 年
期望月薪：NT${profile.get("expected_salary","未填")}
其他補充：{profile.get("additional_info","無")}

請給出 3 個最適合的職位推薦、詳細學習路徑和行動計劃。JSON 格式，勿加任何 markdown。"""

    headers = {
        "x-api-key": api_key,
        "anthropic-version": ANTHROPIC_VERSION,
        "content-type": "application/json",
        "anthropic-beta": "interleaved-thinking-2025-05-14",
    }
    payload = {
        "model": "claude-opus-4-6",
        "max_tokens": 4096,
        "stream": True,
        "thinking": {"type": "adaptive"},
        "system": system,
        "messages": [{"role": "user", "content": user_msg}],
    }

    def generate():
        buf = []
        try:
            with httpx.stream("POST", ANTHROPIC_API_URL, headers=headers,
                              json=payload, timeout=120.0) as r:
                for line in r.iter_lines():
                    if not line.startswith("data: "):
                        continue
                    raw = line[6:]
                    if raw == "[DONE]":
                        break
                    try:
                        event = json.loads(raw)
                    except Exception:
                        continue
                    etype = event.get("type", "")
                    if etype == "content_block_delta":
                        delta = event.get("delta", {})
                        if delta.get("type") == "text_delta":
                            chunk = delta.get("text", "")
                            buf.append(chunk)
                            yield f"data: {json.dumps({'type':'chunk','text':chunk})}\n\n"
                    elif etype == "error":
                        msg = event.get("error", {}).get("message", "Unknown error")
                        yield f"data: {json.dumps({'type':'error','message':msg})}\n\n"
                        return
            parsed = extract_json("".join(buf))
            if parsed:
                yield f"data: {json.dumps({'type':'complete','data':parsed})}\n\n"
            else:
                yield f"data: {json.dumps({'type':'error','message':f'無法解析 AI 回應（{len(buf)} 個片段）'})}\n\n"
        except Exception as exc:
            yield f"data: {json.dumps({'type':'error','message':str(exc)})}\n\n"

    return Response(stream_with_context(generate()), mimetype="text/event-stream",
                    headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

# ── SocketIO events ────────────────────────────────────────────────────────────
@socketio.on('connect')
def on_connect(auth=None):
    user = current_user()
    if user:
        join_room(f"user_{user['id']}")
    elif auth and auth.get('user_id'):
        join_room(f"user_{auth['user_id']}")

@socketio.on('disconnect')
def on_disconnect():
    user = current_user()
    if user:
        leave_room(f"user_{user['id']}")

@socketio.on('send_message')
def on_send_message(data):
    user = current_user()
    if not user:
        return
    receiver_id = data.get('receiver_id')
    content     = data.get('content', '').strip()
    job_id      = data.get('job_id')
    if not content or not receiver_id:
        return
    db = get_db()
    db.execute('INSERT INTO messages (sender_id,receiver_id,job_id,content) VALUES (?,?,?,?)',
               (user['id'], receiver_id, job_id, content))
    db.commit()
    db.close()
    now = datetime.datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')
    msg = {
        'sender_id': user['id'], 'sender_name': user['name'],
        'receiver_id': receiver_id, 'content': content,
        'job_id': job_id, 'created_at': now, 'is_read': 0
    }
    emit('new_message', msg, room=f"user_{receiver_id}")
    emit('new_message', msg, room=f"user_{user['id']}")

if __name__ == '__main__':
    default_port = 5001 if APP_MODE == 'company' else 5000
    port = int(os.environ.get('PORT', default_port))
    socketio.run(app, debug=True, port=port)
