"""Candidate Workday career sites. Public search endpoints; no credentials.
Site names are candidates, not a guarantee of current feed availability.
"""
import json
import re
from urllib.request import Request, urlopen
from concurrent.futures import ThreadPoolExecutor

# (tenant, cluster, site, employer)
SITES=[
("amazon","wd5","Amazon_Jobs","Amazon"),
("walmart","wd5","WalmartExternal","Walmart"),
("target","wd5","targetcareers","Target"),
("cvshealth","wd1","CVS_Health_Careers","CVS Health"),
("unitedhealthgroup","wd1","UHG","UnitedHealth Group"),
("amgen","wd1","Careers","Amgen"),
("biogen","wd1","external","Biogen"),
("gilead","wd1","gileadcareers","Gilead"),
("regeneron","wd1","Careers","Regeneron"),
("pfizer","wd1","PfizerCareers","Pfizer"),
("merck","wd5","MerckCareers","Merck"),
("abbott","wd5","abbottcareers","Abbott"),
("medtronic","wd1","MedtronicCareers","Medtronic"),
("baxter","wd1","Baxter","Baxter"),
("adobe","wd5","external_experienced","Adobe"),
("salesforce","wd12","External_Career_Site","Salesforce"),
("nvidia","wd5","NVIDIAExternalCareerSite","NVIDIA"),
("intel","wd1","External","Intel"),
("autodesk","wd1","Ext","Autodesk"),
("dell","wd1","External","Dell"),
("hp","wd5","ExternalCareerSite","HP"),
("cisco","wd5","Cisco_Careers","Cisco"),
("capitalone","wd12","Capital_One","Capital One"),
("mastercard","wd1","CorporateCareers","Mastercard"),
("visa","wd5","Visa","Visa"),
("fidelity","wd1","FidelityCareers","Fidelity"),
("blackrock","wd1","BlackRock_Professional","BlackRock"),
("morganstanley","wd5","External","Morgan Stanley"),
("wellsfargo","wd1","WellsFargoJobs","Wells Fargo"),
("jll","wd1","jllcareers","JLL"),
("cbre","wd1","CBRE","CBRE"),
("cushwake","wd1","External","Cushman & Wakefield"),
("disney","wd5","disneycareer","Disney"),
("warnerbros","wd5","global","Warner Bros. Discovery"),
("nbcuniversal","wd1","NBCUniversal","NBCUniversal"),
("expedia","wd108","search","Expedia Group"),
("marriott","wd5","MarriottCareers","Marriott"),
("clorox","wd1","Clorox","Clorox"),
("unilever","wd3","Unilever_Experienced_Professionals","Unilever"),
("kimberlyclark","wd1","KCCareers","Kimberly-Clark"),
("mondelez","wd3","MDLZ","Mondelez"),
("generalmills","wd1","GeneralMills","General Mills"),
("landolakes","wd1","LandOLakes_Careers","Land O'Lakes"),
("cargill","wd5","Cargill","Cargill"),
("chevron","wd5","jobs","Chevron"),
("shell","wd3","ShellCareers","Shell"),
("bp","wd3","bpCareers","BP"),
("gevernova","wd5","GEV_Careers","GE Vernova"),
("ge","wd5","GE_ExternalSite","GE Aerospace"),
("boeing","wd1","EXTERNAL_CAREERS","Boeing"),
("rtx","wd5","RTX_External_Careers","RTX"),
("northropgrumman","wd1","Northrop_Grumman_External_Site","Northrop Grumman"),
("gm","wd5","Careers_GM","General Motors"),
("ford","wd5","FordCareers","Ford"),
("cummins","wd1","CumminsCareers","Cummins"),
("caterpillar","wd5","CaterpillarCareers","Caterpillar"),
("deere","wd5","JohnDeere","John Deere"),
("dupont","wd1","DuPontCareers","DuPont"),
("dow","wd1","ExternalCareers","Dow"),
("danaher","wd1","DanaherJobs","Danaher"),
("thermofisher","wd5","ThermoFisherCareers","Thermo Fisher"),
("mckesson","wd3","External_Careers","McKesson"),
("cardinalhealth","wd1","EXT","Cardinal Health"),
("humana","wd5","Humana_External_Career_Site","Humana"),
("hpe","wd5","Jobsathpe","HPE"),
("servicenow","wd5","ServiceNow","ServiceNow"),
("workday","wd5","Workday","Workday"),
("adp","wd1","ADP","ADP"),
("broadridge","wd5","Careers","Broadridge"),
("prudential","wd5","Careers","Prudential"),
("aig","wd1","aig","AIG"),
("travelers","wd5","External","Travelers"),
("statefarm","wd5","StateFarm","State Farm"),
("nationwide","wd1","Nationwide_Career","Nationwide"),
("synchrony","wd5","Careers","Synchrony"),
("usbank","wd1","US_Bank_Careers","US Bank"),
("pnc","wd5","External","PNC"),
("bmo","wd3","External","BMO"),
("manulife","wd3","MFCJH_Jobs","Manulife"),
("sunlife","wd3","Experienced-Jobs","Sun Life"),
("bny","wd5","BNY","BNY"),
("s&pglobal","wd5","SPGI","S&P Global"),
("moodys","wd5","External","Moody's"),
("gartner","wd5","EXT","Gartner"),
("accenture","wd103","AccentureCareers","Accenture"),
("guidehouse","wd1","External","Guidehouse"),
("bostonscientific","wd5","BostonScientific","Boston Scientific"),
("stryker","wd1","StrykerCareers","Stryker"),
("zimmerbiomet","wd5","External","Zimmer Biomet"),
("f5","wd5","f5jobs","F5"),
("akamai","wd1","Careers","Akamai"),
("netapp","wd1","NetAppCareers","NetApp"),
("purestorage","wd5","PureStorage","Pure Storage"),
("motorolasolutions","wd5","Careers","Motorola Solutions"),
("zebra","wd5","ZebraCareers","Zebra Technologies"),
("equifax","wd5","External","Equifax"),
("transunion","wd5","TransUnion","TransUnion"),
("lexisnexis","wd3","RELX","RELX"),
("thomsonreuters","wd5","External_Career_Site","Thomson Reuters"),
("jabil","wd5","Jabil_Careers","Jabil"),
("flextronics","wd1","Careers","Flex"),
("te","wd1","TEConnectivity","TE Connectivity"),
("ametek","wd5","AMETEK","AMETEK"),
("rockwellautomation","wd1","External_Rockwell_Automation","Rockwell Automation"),
("emerson","wd5","EmersonCareers","Emerson"),
("eaton","wd5","Eaton","Eaton"),
("ingersollrand","wd5","External","Ingersoll Rand"),
("otis","wd5","REC_Ext_Gateway","Otis"),
("carrier","wd5","jobs","Carrier"),
("johnsoncontrols","wd5","jci","Johnson Controls"),
]
def request_json(url, payload=None):
    headers={"User-Agent":"AI-Lab-Internship-Assistant/0.2","Accept":"application/json"}
    data=None
    if payload is not None:
        headers["Content-Type"]="application/json"
        data=json.dumps(payload).encode()
    with urlopen(Request(url,data=data,headers=headers),timeout=8) as response:
        return json.load(response)

def fetch(site, plain):
    tenant,cluster,board,company=site
    if not re.fullmatch(r"[a-z0-9-]+",tenant):
        raise ValueError("Invalid candidate tenant")
    root=f"https://{tenant}.{cluster}.myworkdayjobs.com"
    api=f"{root}/wday/cxs/{tenant}/{board}"
    rows={}
    # Broad query captures MBA and summer associate even if not in internship title.
    for query in ("MBA","summer 2027","summer associate"):
        for offset in range(0,200,20):
            result=request_json(api+"/jobs",{"appliedFacets":{},"limit":20,"offset":offset,"searchText":query})
            postings=result["jobPostings"]
            for item in postings:
                path=item.get("externalPath","")
                title=item.get("title","")
                if path.startswith("/job/") and re.search(r"\b(?:interns?|internship|summer\s+associate|summer\s+analyst|co[- ]?op)\b",title,re.I):
                    rows[path]=item
            if len(postings)<20:
                break
    # Fetch full descriptions; incomplete batch is a failed source, not an empty inventory.
    def detail(pair):
        path,item=pair
        info=request_json(api+path)["jobPostingInfo"]
        desc=plain(info.get("jobDescription",""))
        if not desc:
            raise ValueError("Missing job description")
        url=f"{root}/{board}{path}"
        return dict(id=f"workday:{tenant}:{info.get('jobReqId') or path}",company=company,title=info.get("title") or item["title"],location=info.get("location") or item.get("locationsText") or "Not stated",sponsorship="Not stated",evidence="Not stated — eligibility screening not yet connected.",experience="Not stated",deadline="Not stated",description=desc,url=url,source="Workday")
    with ThreadPoolExecutor(max_workers=3) as pool:
        return list(pool.map(detail,rows.items()))
