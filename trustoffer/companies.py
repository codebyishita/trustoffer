"""
Curated map of real recruiter domains.

Two jobs:
  1. Layer 1 uses it as the reference set for lookalike-domain detection.
  2. The "Verify the Real Way" module uses it to build official lookup links.
"""

# domain -> (display name, careers URL)
KNOWN_COMPANIES = {
    "tcs.com":            ("Tata Consultancy Services", "https://www.tcs.com/careers"),
    "infosys.com":        ("Infosys", "https://www.infosys.com/careers"),
    "wipro.com":          ("Wipro", "https://careers.wipro.com"),
    "cognizant.com":      ("Cognizant", "https://careers.cognizant.com"),
    "accenture.com":      ("Accenture", "https://www.accenture.com/in-en/careers"),
    "capgemini.com":      ("Capgemini", "https://www.capgemini.com/careers"),
    "techmahindra.com":   ("Tech Mahindra", "https://careers.techmahindra.com"),
    "hcltech.com":        ("HCLTech", "https://www.hcltech.com/careers"),
    "ltimindtree.com":    ("LTIMindtree", "https://www.ltimindtree.com/careers"),
    "mphasis.com":        ("Mphasis", "https://careers.mphasis.com"),
    "zoho.com":           ("Zoho", "https://www.zoho.com/careers"),
    "freshworks.com":     ("Freshworks", "https://www.freshworks.com/company/careers"),
    "zomato.com":         ("Zomato", "https://www.zomato.com/careers"),
    "swiggy.com":         ("Swiggy", "https://careers.swiggy.com"),
    "flipkart.com":       ("Flipkart", "https://www.flipkartcareers.com"),
    "amazon.com":         ("Amazon", "https://www.amazon.jobs"),
    "microsoft.com":      ("Microsoft", "https://careers.microsoft.com"),
    "google.com":         ("Google", "https://careers.google.com"),
    "adobe.com":          ("Adobe", "https://careers.adobe.com"),
    "salesforce.com":     ("Salesforce", "https://careers.salesforce.com"),
    "oracle.com":         ("Oracle", "https://careers.oracle.com"),
    "sap.com":            ("SAP", "https://jobs.sap.com"),
    "ibm.com":            ("IBM", "https://www.ibm.com/careers"),
    "deloitte.com":       ("Deloitte", "https://www2.deloitte.com/in/en/careers.html"),
    "pwc.com":            ("PwC", "https://www.pwc.in/careers.html"),
    "ey.com":             ("EY", "https://www.ey.com/en_in/careers"),
    "kpmg.com":           ("KPMG", "https://home.kpmg/in/en/home/careers.html"),
    "paytm.com":          ("Paytm", "https://paytm.com/careers"),
    "phonepe.com":        ("PhonePe", "https://www.phonepe.com/careers"),
    "razorpay.com":       ("Razorpay", "https://razorpay.com/jobs"),
    "cred.club":          ("CRED", "https://careers.cred.club"),
    "byjus.com":          ("BYJU'S", "https://byjus.com/careers"),
    "unacademy.com":      ("Unacademy", "https://unacademy.com/careers"),
    "ola.com":            ("Ola", "https://www.olacabs.com/careers"),
    "uber.com":           ("Uber", "https://www.uber.com/careers"),
    "myntra.com":         ("Myntra", "https://careers.myntra.com"),
    "nykaa.com":          ("Nykaa", "https://www.nykaa.com/careers"),
    "meesho.com":         ("Meesho", "https://www.meesho.io/jobs"),
    "dream11.com":        ("Dream11", "https://www.dream11.com/careers"),
    "groww.in":           ("Groww", "https://groww.in/careers"),
    "zerodha.com":        ("Zerodha", "https://zerodha.com/careers"),
    "reliance.com":       ("Reliance Industries", "https://www.ril.com/careers"),
    "jio.com":            ("Jio", "https://careers.jio.com"),
    "airtel.com":         ("Airtel", "https://www.airtel.in/careers"),
    "mahindra.com":       ("Mahindra", "https://www.mahindra.com/careers"),
    "tatamotors.com":     ("Tata Motors", "https://www.tatamotors.com/careers"),
    "larsentoubro.com":   ("Larsen & Toubro", "https://www.larsentoubro.com/careers"),
    "bosch.com":          ("Bosch", "https://www.bosch.in/careers"),
    "siemens.com":        ("Siemens", "https://www.siemens.com/in/en/company/jobs.html"),
    "samsung.com":        ("Samsung", "https://www.samsung.com/in/about-us/careers"),
    "intel.com":          ("Intel", "https://jobs.intel.com"),
    "nvidia.com":         ("NVIDIA", "https://www.nvidia.com/en-in/about-nvidia/careers"),
    "qualcomm.com":       ("Qualcomm", "https://www.qualcomm.com/company/careers"),
    "cisco.com":          ("Cisco", "https://jobs.cisco.com"),
    "vmware.com":         ("VMware", "https://careers.vmware.com"),
    "atlassian.com":      ("Atlassian", "https://www.atlassian.com/company/careers"),
    "goldmansachs.com":   ("Goldman Sachs", "https://www.goldmansachs.com/careers"),
    "jpmorgan.com":       ("JPMorgan Chase", "https://careers.jpmorgan.com"),
    "morganstanley.com":  ("Morgan Stanley", "https://www.morganstanley.com/careers"),
    "hdfcbank.com":       ("HDFC Bank", "https://www.hdfcbank.com/personal/about-us/careers"),
    "icicibank.com":      ("ICICI Bank", "https://www.icicicareers.com"),
    "axisbank.com":       ("Axis Bank", "https://www.axisbank.com/careers"),
    "sbi.co.in":          ("State Bank of India", "https://bank.sbi/careers"),
    "internshala.com":    ("Internshala", "https://internshala.com"),
    "naukri.com":         ("Naukri", "https://www.naukri.com"),
    "linkedin.com":       ("LinkedIn", "https://www.linkedin.com/jobs"),
}

REAL_DOMAINS = list(KNOWN_COMPANIES.keys())


def careers_url(domain: str):
    entry = KNOWN_COMPANIES.get(domain)
    return entry[1] if entry else None


def display_name(domain: str):
    entry = KNOWN_COMPANIES.get(domain)
    return entry[0] if entry else None
