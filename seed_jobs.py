"""
執行方式：python seed_jobs.py
自動建立 5 間示範企業 + 50 筆隨機職缺
"""
import random
from database import get_db, init_db
from werkzeug.security import generate_password_hash

init_db()

# ── 示範企業 ──────────────────────────────────────────────────────────────────
COMPANIES = [
    {"name": "台積電科技", "email": "hr@tsmc-demo.com", "industry": "半導體", "location": "新竹市", "size": "500 人以上", "desc": "全球最大晶圓代工廠，致力於半導體先進製程研發。"},
    {"name": "鴻海精密", "email": "hr@foxconn-demo.com", "industry": "電子製造", "location": "台北市", "size": "500 人以上", "desc": "全球最大電子製造服務商，AI 伺服器與 EV 電動車新事業快速擴展。"},
    {"name": "聯發科技", "email": "hr@mediatek-demo.com", "industry": "資訊科技", "location": "新竹市", "size": "500 人以上", "desc": "全球前三大 IC 設計公司，深耕 5G、AI 晶片與物聯網領域。"},
    {"name": "富邦金融科技", "email": "hr@fubon-demo.com", "industry": "金融服務", "location": "台北市", "size": "201–500 人", "desc": "台灣領先的金融科技公司，打造數位銀行與 AI 風控平台。"},
    {"name": "綠界科技", "email": "hr@ecpay-demo.com", "industry": "電商/零售", "location": "台北市", "size": "51–200 人", "desc": "台灣最大第三方支付平台，服務超過 30 萬家電商商家。"},
]

# ── 職缺資料庫 ────────────────────────────────────────────────────────────────
JOB_POOL = [
    # 軟體工程
    {"title": "資深後端工程師", "type": "full-time", "sal": (90000, 140000), "desc": "負責微服務架構設計與高並發系統開發，使用 Go/Python/Java 技術棧，參與核心交易系統建設。", "req": "5年以上後端開發經驗，熟悉 Kubernetes/Docker，有大型系統設計經驗者優先。"},
    {"title": "前端工程師（React）", "type": "full-time", "sal": (70000, 110000), "desc": "開發與維護公司核心 Web 應用，打造流暢的使用者體驗，參與前端架構規劃。", "req": "3年以上 React 開發經驗，熟悉 TypeScript、REST API 串接，有 Next.js 經驗加分。"},
    {"title": "全端工程師", "type": "full-time", "sal": (75000, 120000), "desc": "獨立負責功能模組從設計到上線，涵蓋前後端開發與資料庫設計。", "req": "熟悉 Node.js + React 或 Python + Vue，有獨立完成專案經驗。"},
    {"title": "iOS 工程師", "type": "full-time", "sal": (80000, 130000), "desc": "開發與優化公司旗艦 iOS App，負責效能調優與新功能實作。", "req": "3年以上 Swift 開發經驗，熟悉 UIKit/SwiftUI，App Store 上架經驗必備。"},
    {"title": "Android 工程師", "type": "full-time", "sal": (75000, 125000), "desc": "負責 Android 應用開發與維護，與 iOS 團隊並行開發新功能。", "req": "3年以上 Kotlin/Java 開發經驗，熟悉 MVVM 架構，有千萬級 DAU App 經驗加分。"},
    {"title": "嵌入式系統工程師", "type": "full-time", "sal": (70000, 115000), "desc": "開發 IoT 裝置韌體，負責硬體驅動程式撰寫與系統整合測試。", "req": "熟悉 C/C++、RTOS，有 ARM Cortex-M 或 Linux 嵌入式系統開發經驗。"},
    {"title": "Junior 前端工程師", "type": "full-time", "sal": (45000, 65000), "desc": "協助開發公司內部管理系統與官方網站，在資深工程師指導下快速成長。", "req": "熟悉 HTML/CSS/JavaScript，有 React 或 Vue 基礎，應屆畢業生歡迎。"},
    {"title": "後端工程師（Python）", "type": "full-time", "sal": (65000, 105000), "desc": "開發 AI 推薦系統後端 API，整合機器學習模型至生產環境。", "req": "熟悉 Python/FastAPI/Django，有 ML 模型部署經驗者優先。"},
    {"title": "軟體工程師（實習）", "type": "intern", "sal": (28000, 35000), "desc": "加入工程團隊，參與真實產品開發，獲得完整業界實習經驗。", "req": "大學三四年級或研究所在學，熟悉任一程式語言，學習意願強烈。"},
    {"title": "技術主管（Engineering Manager）", "type": "full-time", "sal": (150000, 220000), "desc": "帶領 10 人以上工程團隊，負責技術規劃、人才培育與跨部門協作。", "req": "8年以上軟體工程經驗，3年以上管理經驗，具備系統架構設計能力。"},

    # AI / 資料科學
    {"title": "AI 工程師", "type": "full-time", "sal": (120000, 180000), "desc": "研發大型語言模型應用，建立 RAG 系統與 AI Agent，推動 AI 產品落地。", "req": "熟悉 PyTorch/TensorFlow，有 LLM fine-tuning 或 prompt engineering 實務經驗。"},
    {"title": "資料科學家", "type": "full-time", "sal": (90000, 140000), "desc": "建立用戶行為預測模型、推薦系統與風控模型，驅動數據驅動決策。", "req": "統計學或資訊相關碩士以上，熟悉 Python/R/SQL，有 A/B Testing 實務經驗。"},
    {"title": "機器學習工程師", "type": "full-time", "sal": (100000, 160000), "desc": "負責 ML Pipeline 建設、模型訓練優化與生產部署，打造 MLOps 基礎設施。", "req": "熟悉 MLflow/Kubeflow，有大規模模型訓練與 GPU 叢集管理經驗。"},
    {"title": "資料工程師", "type": "full-time", "sal": (85000, 130000), "desc": "建立與維護公司數據倉儲，開發 ETL Pipeline，確保數據品質與可用性。", "req": "熟悉 Apache Spark/Kafka/Airflow，有 dbt 或數據建模經驗，熟悉 SQL。"},
    {"title": "電腦視覺工程師", "type": "full-time", "sal": (100000, 155000), "desc": "開發工廠自動視覺檢測系統，研究物件偵測與瑕疵分類算法。", "req": "熟悉 OpenCV/PyTorch，有 YOLO/Detectron 等目標偵測模型實務經驗。"},
    {"title": "NLP 研究工程師", "type": "full-time", "sal": (110000, 170000), "desc": "研究中文自然語言處理技術，開發問答系統、情感分析與文字摘要模型。", "req": "NLP 相關論文發表經驗，熟悉 Transformer 架構，有 BERT/GPT 微調經驗。"},
    {"title": "資料分析師", "type": "full-time", "sal": (55000, 85000), "desc": "分析用戶行為數據、建立 Dashboard，支援產品與行銷團隊決策。", "req": "熟悉 SQL、Excel/Google Sheets，有 Tableau 或 Power BI 經驗，邏輯思考清晰。"},

    # 雲端 / DevOps / 資安
    {"title": "雲端架構師", "type": "full-time", "sal": (130000, 200000), "desc": "規劃公司雲端遷移策略，設計高可用性多雲架構，導入 FinOps 成本優化。", "req": "AWS/GCP/Azure 架構師認證，10年以上 IT 經驗，有大型雲端遷移專案。"},
    {"title": "DevOps 工程師", "type": "full-time", "sal": (90000, 140000), "desc": "建立 CI/CD Pipeline，維護 Kubernetes 叢集，推動 Infrastructure as Code。", "req": "熟悉 Terraform/Helm/ArgoCD，有大規模 K8s 生產環境管理經驗。"},
    {"title": "資安工程師", "type": "full-time", "sal": (90000, 145000), "desc": "執行滲透測試、漏洞掃描，建立零信任安全架構，處理資安事件應變。", "req": "CISSP 或 CEH 認證優先，熟悉 SIEM/SOAR，有紅隊演練經驗者加分。"},
    {"title": "SRE 工程師", "type": "full-time", "sal": (95000, 150000), "desc": "確保系統 SLA 達標，建立可觀測性平台，優化系統可靠性與故障恢復能力。", "req": "熟悉 Prometheus/Grafana/OpenTelemetry，有大型服務 On-Call 輪值經驗。"},
    {"title": "網路工程師", "type": "full-time", "sal": (65000, 100000), "desc": "維護公司網路基礎設施，規劃 SD-WAN 部署，處理網路故障排除。", "req": "CCNA/CCNP 認證，熟悉 BGP/OSPF 路由協議，有 IDC 機房管理經驗。"},

    # 產品 / 設計
    {"title": "產品經理（AI 產品）", "type": "full-time", "sal": (100000, 160000), "desc": "主導 AI 產品從 0 到 1，定義產品策略、撰寫 PRD，協調工程與設計團隊。", "req": "5年以上 PM 經驗，有 AI/ML 產品落地經驗，熟悉 OKR 與數據驅動決策。"},
    {"title": "資深 UI/UX 設計師", "type": "full-time", "sal": (75000, 120000), "desc": "負責產品端到端體驗設計，建立設計系統，與 PM 及工程師緊密合作。", "req": "5年以上 UX 設計經驗，熟悉 Figma，有 Design System 建構經驗，作品集必備。"},
    {"title": "產品設計師", "type": "full-time", "sal": (60000, 95000), "desc": "參與產品功能設計，執行用戶研究，輸出 Wireframe 與 Prototype。", "req": "3年以上 UI/UX 設計經驗，熟悉 Figma/Sketch，有 B2B SaaS 設計經驗加分。"},
    {"title": "產品經理（電商）", "type": "full-time", "sal": (80000, 130000), "desc": "負責電商平台功能規劃，分析購物漏斗與轉換率，推動 GMV 成長。", "req": "3年以上電商 PM 經驗，熟悉 A/B Testing，有跨境電商或 Marketplace 經驗。"},
    {"title": "視覺設計師", "type": "full-time", "sal": (50000, 80000), "desc": "製作品牌視覺物料、社群媒體素材與行銷活動設計，維護品牌一致性。", "req": "熟悉 Illustrator/Photoshop/After Effects，有品牌設計或廣告公司背景。"},
    {"title": "UX 研究員", "type": "full-time", "sal": (65000, 100000), "desc": "規劃並執行用戶訪談、可用性測試與問卷調查，提供洞察支援產品決策。", "req": "熟悉定性與定量研究方法，有 Usability Testing 與 Eye-tracking 經驗。"},

    # 行銷 / 業務
    {"title": "數位行銷經理", "type": "full-time", "sal": (70000, 110000), "desc": "統籌 SEO/SEM/社群媒體廣告，管理行銷預算，追蹤 ROAS 與 CAC 指標。", "req": "5年以上數位行銷經驗，熟悉 Google Ads/Meta Ads，有電商行銷操盤經驗。"},
    {"title": "內容行銷專員", "type": "full-time", "sal": (45000, 70000), "desc": "撰寫部落格文章、白皮書與社群貼文，建立品牌知識領導力。", "req": "優秀中英文寫作能力，了解 SEO 基礎，有科技產業或 SaaS 公司內容經驗。"},
    {"title": "業務開發經理（BD）", "type": "full-time", "sal": (80000, 150000), "desc": "開拓企業大客戶，建立策略合作夥伴關係，推動 ARR 成長目標。", "req": "5年以上 B2B 業務經驗，有 SaaS 或金融科技銷售背景，英語流利。"},
    {"title": "客戶成功經理（CSM）", "type": "full-time", "sal": (60000, 95000), "desc": "管理企業客戶關係，確保客戶成功使用產品，提升續約率與擴展收入。", "req": "3年以上 CSM 或客戶服務經驗，強烈的客戶服務意識，熟悉 CRM 系統。"},
    {"title": "社群媒體管理員", "type": "part-time", "sal": (35000, 55000), "desc": "管理公司 Instagram、Facebook、LinkedIn 帳號，策劃社群活動並回覆留言。", "req": "熟悉社群媒體操作，有粉絲頁管理經驗，創意內容製作能力，兼職每週約 25 小時。"},

    # 半導體 / 硬體
    {"title": "IC 設計工程師", "type": "full-time", "sal": (100000, 160000), "desc": "負責類比/數位混合訊號 IC 設計，參與 5G 基頻晶片研發與驗證。", "req": "電子工程碩士以上，熟悉 Verilog/VHDL，有 RTL 設計與 FPGA 驗證經驗。"},
    {"title": "製程整合工程師", "type": "full-time", "sal": (90000, 140000), "desc": "負責先進製程整合，分析良率問題，推動製程持續改善。", "req": "材料/化工/電子相關碩士，有 FAB 廠工作經驗，熟悉 SEM/TEM 分析。"},
    {"title": "硬體工程師（PCB）", "type": "full-time", "sal": (70000, 110000), "desc": "設計高速訊號電路板，負責電源完整性分析與 EMC 測試。", "req": "熟悉 Altium Designer，有 PCIe/DDR5 高速電路設計經驗，SI/PI 分析能力。"},
    {"title": "測試工程師（ATE）", "type": "full-time", "sal": (65000, 100000), "desc": "開發半導體測試程式，負責 CP/FT 測試流程規劃與良率提升。", "req": "熟悉 Advantest/Teradyne 測試機台，有 RF/Mixed-Signal 測試經驗。"},
    {"title": "機構工程師", "type": "full-time", "sal": (60000, 95000), "desc": "設計消費性電子產品機構件，負責 3D 建模、公差分析與供應商管理。", "req": "熟悉 SolidWorks/CATIA，有消費性電子 NPI 開發經驗，了解射出成型製程。"},

    # 金融科技
    {"title": "量化分析師（Quant）", "type": "full-time", "sal": (130000, 200000), "desc": "開發量化交易策略，建立風險模型，分析金融市場數據。", "req": "數學/統計/物理博士，熟悉 Python/R 量化分析，有 CFA 或衍生品交易經驗。"},
    {"title": "區塊鏈工程師", "type": "full-time", "sal": (100000, 160000), "desc": "開發智能合約與 DeFi 協議，建立跨鏈橋接架構。", "req": "熟悉 Solidity/Rust，有 Ethereum/Solana 主網部署經驗，了解密碼學原理。"},
    {"title": "合規分析師（AML）", "type": "full-time", "sal": (60000, 95000), "desc": "負責反洗錢監控與可疑交易調查，確保符合 FSC 法規要求。", "req": "CAMS 認證優先，熟悉台灣金融法規，有銀行或券商合規工作經驗。"},
    {"title": "財務分析師", "type": "full-time", "sal": (55000, 90000), "desc": "製作財務模型與投資分析報告，支援 M&A 盡職調查與 IPO 準備。", "req": "CFA 考生優先，熟悉 DCF/LBO 財務建模，有投資銀行或四大會計師事務所經驗。"},

    # 人資 / 行政
    {"title": "人才招募專員", "type": "full-time", "sal": (50000, 80000), "desc": "負責技術職位全程招募，維護人才池，優化招募流程與雇主品牌。", "req": "3年以上 IT 招募經驗，熟悉 LinkedIn Recruiter，有使用 ATS 系統經驗。"},
    {"title": "人資業務夥伴（HRBP）", "type": "full-time", "sal": (70000, 110000), "desc": "支援業務單位人資需求，推動組織發展、績效管理與人才留任計畫。", "req": "5年以上 HRBP 或人資管理經驗，具備組織診斷與變革管理能力。"},

    # 兼職/約聘/其他
    {"title": "技術文件撰寫師（約聘）", "type": "contract", "sal": (50000, 75000), "desc": "撰寫 API 文件、使用者手冊與技術規格書，與工程師密切合作確保準確性。", "req": "優秀中英文技術寫作能力，了解 API 文件格式（OpenAPI/Swagger），約聘 6 個月起。"},
    {"title": "IT 支援工程師", "type": "full-time", "sal": (40000, 60000), "desc": "處理公司員工電腦軟硬體問題，維護辦公室網路與設備。", "req": "CompTIA A+ 或同等能力，有企業 IT 支援經驗，溝通能力良好。"},
    {"title": "業務助理（兼職）", "type": "part-time", "sal": (30000, 45000), "desc": "協助業務團隊建立客戶資料、準備提案文件與安排會議行程。", "req": "熟悉 Office 軟體，細心負責，有業務支援或行政助理經驗，兼職每週 20 小時。"},
    {"title": "軟體測試工程師（QA）", "type": "full-time", "sal": (60000, 95000), "desc": "制定測試計畫，開發自動化測試腳本，確保產品品質與發布穩定性。", "req": "熟悉 Selenium/Playwright 自動化測試，有 API 測試與效能測試經驗。"},
    {"title": "技術客服專員", "type": "full-time", "sal": (42000, 62000), "desc": "協助客戶解決技術問題，收集回饋並與產品團隊溝通改善方向。", "req": "具備基本技術背景，溝通能力優秀，有 SaaS 產品客服或技術支援經驗。"},
    {"title": "供應鏈分析師", "type": "full-time", "sal": (58000, 90000), "desc": "分析供應商績效，優化庫存管理，建立供應鏈可視化 Dashboard。", "req": "熟悉 SQL/Excel，了解供應鏈管理原理，有 ERP 系統使用經驗（SAP/Oracle）。"},
    {"title": "電商營運專員", "type": "full-time", "sal": (45000, 70000), "desc": "管理蝦皮、momo、PChome 等平台商品上架與促銷活動，追蹤銷售數據。", "req": "有電商平台操作經驗，熟悉廣告投放與 SEO 優化，數字敏感度高。"},
]

LOCATIONS = ["台北市", "新北市", "新竹市", "台中市", "台南市", "高雄市", "桃園市", "台北市（遠端）"]

def seed():
    db = get_db()

    # 建立企業帳號
    company_ids = []
    for c in COMPANIES:
        existing = db.execute('SELECT id FROM users WHERE email=?', (c['email'],)).fetchone()
        if existing:
            uid = existing[0]
            print(f"  企業已存在：{c['name']}")
        else:
            db.execute('INSERT INTO users (name,email,password,role) VALUES (?,?,?,?)',
                       (c['name'], c['email'], generate_password_hash('demo1234'), 'company'))
            db.commit()
            uid = db.execute('SELECT id FROM users WHERE email=?', (c['email'],)).fetchone()[0]
            db.execute('''INSERT INTO company_profiles (user_id,company_name,industry,location,size,description)
                          VALUES (?,?,?,?,?,?)''',
                       (uid, c['name'], c['industry'], c['location'], c['size'], c['desc']))
            db.commit()
            print(f"  已建立企業：{c['name']}")
        company_ids.append(uid)

    # 生成 50 筆職缺
    random.shuffle(JOB_POOL)
    jobs_to_insert = JOB_POOL[:50] if len(JOB_POOL) >= 50 else JOB_POOL * 2
    jobs_to_insert = jobs_to_insert[:50]

    count = 0
    for job in jobs_to_insert:
        company_id = random.choice(company_ids)
        sal_min, sal_max = job["sal"]
        # 小幅隨機化薪資
        sal_min = sal_min + random.randint(-1,2) * 5000
        sal_max = sal_max + random.randint(-1,3) * 5000
        location = random.choice(LOCATIONS) if random.random() > 0.5 else \
                   db.execute('SELECT location FROM company_profiles WHERE user_id=?', (company_id,)).fetchone()[0]

        db.execute('''INSERT INTO job_listings
            (company_id,title,description,requirements,salary_min,salary_max,location,job_type,status)
            VALUES (?,?,?,?,?,?,?,?,?)''',
            (company_id, job["title"], job["desc"], job["req"],
             sal_min, sal_max, location, job["type"], "active"))
        count += 1

    db.commit()
    db.close()
    print(f"\n完成！已插入 {count} 筆職缺")
    print("\n示範企業帳號（密碼皆為 demo1234）：")
    for c in COMPANIES:
        print(f"  {c['name']:12s}  {c['email']}")

if __name__ == '__main__':
    print("開始生成示範資料...")
    seed()
