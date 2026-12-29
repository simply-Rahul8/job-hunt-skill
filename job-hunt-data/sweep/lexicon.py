import os, re, sys, zipfile
from config import HOME, PROFILE, MAX_EXP, MIN_EXP
from xml.etree import ElementTree as ET
R, I = 1, 2   # third field: R literal on resume, I implied. All 0 here: your resume file and profile.json scoring.related_skills decide
LEX = [('Python',r'\bpython\b',0),('Java',r'\bjava\b(?!\s*script)',0),('JavaScript',r'\bjavascript\b|\becmascript\b|\bjs\b',0),('TypeScript',r'\btypescript\b',0),('C#',r'c#|c-sharp|\bcsharp\b',0),('.NET',r'\.net\b|\bdotnet\b',0),('C++',r'c\+\+',0),('Go',r'\bgolang\b|\bgo (?:lang|programming)\b',0),('Rust',r'\brust\b',0),('Scala',r'\bscala\b',0),('Kotlin',r'\bkotlin\b',0),('Swift',r'\bswift\b',0),('Ruby',r'\bruby\b',0),('PHP',r'\bphp\b',0),('SQL',r'\bsql\b',0),('NoSQL',r'\bnosql\b',0),
('FastAPI',r'\bfastapi\b',0),('Flask',r'\bflask\b',0),('Django',r'\bdjango\b',0),('Spring',r'\bspring(?: boot)?\b',0),('Node.js',r'node\.?js\b|\bnodejs\b',0),('Express',r'express\.?js|\bexpressjs\b',0),('React',r'\breact(?:\.?js)?\b',0),('Angular',r'\bangular(?:js)?\b',0),('Vue',r'\bvue(?:\.?js)?\b',0),('Next.js',r'next\.?js',0),('HTML/CSS',r'\bhtml5?\b|\bcss3?\b',0),('REST APIs',r'\brestful\b|\brest[ -]?(?:apis?|services?|endpoints?|interfaces?)\b|\bapis?\b',0),('GraphQL',r'\bgraphql\b',0),('gRPC',r'\bgrpc\b',0),('Microservices',r'micro-?services?',0),
('PostgreSQL',r'postgres(?:ql)?',0),('MySQL',r'\bmysql\b',0),('MongoDB',r'\bmongo(?:db)?\b',0),('Redis',r'\bredis\b',0),('Elasticsearch',r'elastic ?search|opensearch',0),('Kafka',r'\bkafka\b',0),('Spark',r'\bspark\b|pyspark',0),('Hadoop',r'\bhadoop\b',0),('Airflow',r'\bairflow\b',0),('Snowflake',r'\bsnowflake\b',0),('Databricks',r'\bdatabricks\b',0),('ETL',r'\betl\b',0),
('AWS',r'\baws\b|amazon web services',0),('Azure',r'\bazure\b',0),('GCP',r'\bgcp\b|google cloud',0),('Docker',r'\bdocker\b|containeri[sz]',0),('Kubernetes',r'kubernetes|\bk8s\b',0),('Terraform',r'\bterraform\b',0),('CI/CD',r'ci\s*/\s*cd|continuous (?:integration|delivery|deployment)',0),('Jenkins',r'\bjenkins\b',0),('GitHub Actions',r'github actions',0),('Git',r'\bgit\b|github|gitlab',0),('Linux',r'\blinux\b|\bunix\b',0),('DevOps',r'\bdevops\b',0),('Infrastructure as code',r'infrastructure as code|\biac\b|cloudformation|\bbicep\b',0),('Serverless/Lambda',r'\blambda\b|serverless',0),('Bedrock/Azure OpenAI',r'bedrock|azure openai',0),('SageMaker',r'\bsagemaker\b',0),('Vertex AI',r'vertex ai',0),('Observability',r'observability|prometheus|grafana|datadog|splunk|cloudwatch',0),
('LLM',r'\bllms?\b|large language models?',0),('Generative AI',r'generative ai|\bgenai\b|\bgen ai\b|gen-ai',0),('RAG',r'\brag\b|retrieval[- ]augmented',0),('LangChain',r'\blangchain\b',0),('LangGraph',r'\blanggraph\b',0),('LlamaIndex',r'llama-?index',0),('CrewAI',r'\bcrewai\b',0),('AutoGen',r'\bautogen\b',0),('Prompt engineering',r'prompt engineering|prompting|\bprompts\b',0),('OpenAI',r'\bopenai\b|\bgpt-?\d?',0),('Claude/Anthropic',r'\bclaude\b|anthropic',0),('Gemini',r'\bgemini\b',0),('Hugging Face',r'hugging ?face|\btransformers\b',0),('PyTorch',r'\bpytorch\b',0),('TensorFlow',r'tensorflow',0),('Keras',r'\bkeras\b',0),('scikit-learn',r'scikit|sklearn',0),('Pandas',r'\bpandas\b',0),('NumPy',r'\bnumpy\b',0),('OpenCV',r'\bopencv\b',0),('NLP',r'\bnlp\b|natural language processing',0),('Computer vision',r'computer vision',0),('Machine learning',r'machine learning|\bml\b',0),('Deep learning',r'deep learning',0),('MLOps',r'mlops|mlflow|kubeflow',0),('Vector databases',r'vector (?:database|db|store|search)s?|\bfaiss\b|pinecone|milvus|pgvector|weaviate|chroma|qdrant',0),('Embeddings',r'\bembeddings?\b',0),('AI agents',r'agentic|ai agents?|\bagents\b|multi-agent',0),('MCP',r'\bmcp\b|model context protocol',0),('Fine-tuning',r'fine[- ]?tun',0),('Evaluation',r'\bevals?\b|\bragas\b|llm-as-a-judge',0),('Pydantic',r'\bpydantic\b',0),('Knowledge graph',r'knowledge graph|neo4j|graphrag',0),('Recommendation systems',r'recommend(?:er|ation) systems?',0),
('Data structures',r'data structures|\balgorithms?\b',0),('System design',r'system design|software design|low[- ]level design|high[- ]level design',0),('Distributed systems',r'distributed systems?',0),('Unit testing',r'unit test|pytest|\bjunit\b|test automation|\btdd\b|integration test',0),('Agile',r'\bagile\b|\bscrum\b|\bkanban\b',0),('OOP',r'object[- ]oriented|\boop\b',0),('Auth (JWT/OAuth)',r'oauth|\bjwt\b|\bsso\b',0),('Jira',r'\bjira\b',0),('Automation',r'\bautomation\b|\bzapier\b',0),
('Conversational AI platforms',r'\brasa\b|dialogflow|yellow\.ai|kore\.ai|cognigy|amazon lex|bot framework|chatbot platforms?',0),('CRM and platform tools',r'zendesk|salesforce platform|\bapex\b|servicenow platform|dynamics 365|\babap\b',0),('BI tools',r'power ?bi|tableau|looker|qlik',0),('Test automation tools',r'selenium|playwright|cypress|appium',0),('Hardware and embedded',r'verilog|systemverilog|\bvhdl\b|\brtl\b|\bfpga\b|\basic\b|\brtos\b|embedded c|\bpcb\b|\bspice\b|\bmatlab\b|firmware|device driver',0),('Messaging queues',r'rabbitmq|\bsqs\b|\bkinesis\b|pub/sub',0),('C language',r'\bc programming\b|\bc language\b|\bansi c\b|\bc/c\+\+',0),('Mobile',r'\bandroid\b|\bios\b|react native|flutter',0),('Data warehouse',r'data warehous|redshift|bigquery|synapse',0)]
RX = [(c, re.compile(p, re.I), f) for c, p, f in LEX]

def skills(t):
    return [(c, f) for c, r, f in RX if r.search(t)]

# Relevance uses the skills the user's ACTUAL resume holds (read from the resume file, not the hand-set flags above)
# plus the related skills you have but the resume doesn't name (profile.json scoring.related_skills): both count, related ones are listed apart.
RESUME = os.path.expanduser(os.environ.get('JH_RESUME') or PROFILE.get('cv', {}).get('resume_path') or os.path.join(HOME, 'cv_base.md'))
def resume_text(path=RESUME):
    if path.lower().endswith('.docx'):
        W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
        doc = ET.fromstring(zipfile.ZipFile(path).read('word/document.xml'))
        return '\n'.join(''.join(t.text or '' for t in p.iter(W + 't')) for p in doc.iter(W + 'p'))   # runs joined per paragraph, so "C" + "#" reads as C#
    return open(path, encoding='utf-8').read()
try:
    ON_RESUME = {c for c, _ in skills(resume_text())}
except OSError:   # resume file moved: score with no resume skills, and say so
    print(f'lexicon: resume not found at {RESUME}; set cv.resume_path in profile.json (or JH_RESUME)', file=sys.stderr)
    ON_RESUME = set()
IMPLIED = set(PROFILE.get('scoring', {}).get('related_skills', [])) - ON_RESUME

def score(t):
    s = [c for c, _ in skills(t)]; n = len(s)
    lit = [c for c in s if c in ON_RESUME]; rel = [c for c in s if c in IMPLIED]
    return {'n': n, 'pct': round(100 * (len(lit) + len(rel)) / n) if n >= 4 else None,
            'exactPct': round(100 * len(lit) / n) if n >= 4 else None,   # resume wording only: what an ATS sees
            'have': lit + rel, 'gaps': [c for c in s if c not in ON_RESUME and c not in IMPLIED], 'related': rel}

def exp_years(t):
    out = []
    for m in re.finditer(r'(\d{1,2})\s*(?:\+|(?:-|–|—|to)\s*(\d{1,2})\s*\+?)?\s*(?:years?|yrs?)\b', t, re.I):
        ctx = t[max(0, m.start() - 70): m.end() + 70].lower()
        if re.search(r'experience|exp\b|expertise|background|hands-on', ctx):
            if int(m.group(1)) >= 15: continue   # company blurb ("20+ years of experience serving..."), not a requirement
            out.append((int(m.group(1)), int(m.group(2)) if m.group(2) else None))
    return out

def exp_ok(ex):
    """True if the first stated requirement is within reach (min <= MAX_EXP, max >= MIN_EXP or open)."""
    if not ex: return None
    lo, hi = ex[0]
    return lo <= MAX_EXP and (hi is None or hi >= MIN_EXP)

PRODUCT = re.compile(r"google|alphabet|microsoft|amazon|\baws\b|\bapple\b|\bmeta\b|facebook|oracle|salesforce|adobe|nvidia|qualcomm|\bintel\b|\bamd\b|advanced micro|micron|cisco|servicenow|\buber\b|\bvisa\b|mastercard|paypal|walmart|\bdell\b|hewlett|\bhp\b|\bhpe\b|vmware|broadcom|autodesk|workday|\bsap\b|\bibm\b|intuit|ebay|expedia|booking\.com|atlassian|\bzoom\b|okta|twilio|splunk|palo alto|fortinet|citrix|cloud software|\bpega|verisk|factset|s&p global|thomson reuters|liveramp|demandbase|backbase|blue yonder|dazn|cornerstone|epicor|\binfor\b|experian|samsung|synopsys|cadence|mathworks|ansys|nutanix|netapp|western digital|marvell|texas instruments|analog devices|zscaler|crowdstrike|snowflake|databricks|mongodb|confluent|stripe|netflix|linkedin|github|gitlab|sprinklr|freshworks|honeywell|siemens|\bbosch\b|schneider|philips|\bge (?:health|vernova|aerospace)|ericsson|nokia|thales|typeface|\bnotion\b|rubrik|nielsen|zebra|trimble|bentley|veeva|cvent|hyland|opentext|progress software|electronic arts|\bea\b", re.I)
