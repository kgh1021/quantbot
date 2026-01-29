"""
Job Board Sources for QuantBot

Curated list of job boards specializing in quantitative finance roles.
"""

JOB_BOARDS = {
    # Specialized Quant Job Boards
    "openquant": {
        "name": "OpenQuant",
        "url": "https://openquant.co/",
        "description": "#1 Quant Job Board - Quant Research, Trading, Developer, Data Science, ML roles",
        "specialties": ["quant research", "quant trading", "quant developer", "data science", "ML"],
        "priority": 1,
    },
    "wallstreetquants": {
        "name": "WallStreetQuants",
        "url": "https://www.thewallstreetquants.com/jobs",
        "description": "Top firms: Bridgewater, Tower, HRT, Akuna, IMC, PDT, AQR, DRW, Citadel",
        "specialties": ["hedge funds", "prop trading", "internships"],
        "priority": 1,
    },
    "simplify": {
        "name": "Simplify Jobs",
        "url": "https://simplify.jobs/l/Top-Quant-Finance-Jobs",
        "description": "Curated quant finance jobs from startups to established hedge funds",
        "specialties": ["internships", "new grad", "software", "trading", "research"],
        "priority": 2,
    },
    "quantinsti": {
        "name": "QuantInsti",
        "url": "https://www.quantinsti.com/quant-jobs",
        "description": "Global network of 300+ partners, Quant Analyst, Developer, Risk Manager roles",
        "specialties": ["quant analyst", "quant developer", "risk manager", "algo trading"],
        "priority": 2,
    },

    # Specialized Recruiters
    "selby_jennings": {
        "name": "Selby Jennings",
        "url": "https://www.selbyjennings.com/en-us/jobs/f-hedge-fund",
        "description": "Hedge fund specialist recruiter - investment analysis, quant research, portfolio strategy",
        "specialties": ["hedge funds", "long/short equity", "macro strategy", "quant modeling"],
        "priority": 2,
    },
    "efinancialcareers": {
        "name": "eFinancialCareers",
        "url": "https://www.efinancialcareers.com/",
        "description": "Finance-focused job board with strong quant section",
        "specialties": ["banking", "hedge funds", "asset management", "fintech"],
        "priority": 2,
    },

    # General Job Boards (with quant filters)
    "linkedin": {
        "name": "LinkedIn Jobs",
        "url": "https://www.linkedin.com/jobs/quantitative-finance-jobs",
        "description": "Large job board, good for company research and networking",
        "specialties": ["all levels", "networking", "company research"],
        "priority": 3,
    },
    "indeed": {
        "name": "Indeed",
        "url": "https://www.indeed.com/q-Quantitative-Finance-jobs.html",
        "description": "Broad job aggregator with many quant listings",
        "specialties": ["all levels", "salary data", "company reviews"],
        "priority": 3,
    },
    "glassdoor": {
        "name": "Glassdoor",
        "url": "https://www.glassdoor.com/Job/quantitative-analyst-jobs-SRCH_KO0,20.htm",
        "description": "Jobs with salary info and company reviews",
        "specialties": ["salary transparency", "company culture", "interview prep"],
        "priority": 3,
    },
    "ziprecruiter": {
        "name": "ZipRecruiter",
        "url": "https://www.ziprecruiter.com/Jobs/Quant-Trading",
        "description": "Job aggregator with salary ranges ($134k-$220k typical for quant roles)",
        "specialties": ["salary ranges", "quick apply"],
        "priority": 3,
    },

    # Niche / Specialty
    "quantstart": {
        "name": "QuantStart",
        "url": "https://www.quantstart.com/articles/Getting-a-Job-in-a-Top-Tier-Quant-Hedge-Fund/",
        "description": "Educational resource with job hunting guides and firm lists",
        "specialties": ["career advice", "interview prep", "firm research"],
        "priority": 4,
    },
    "streetofwalls": {
        "name": "Street of Walls",
        "url": "https://www.streetofwalls.com/finance-training-courses/quantitative-hedge-fund-training/",
        "description": "Quant recruiting insights and training resources",
        "specialties": ["recruiting process", "training", "interview prep"],
        "priority": 4,
    },
}

# Firm-specific career pages (top quant firms)
TOP_FIRMS = {
    "citadel": "https://www.citadel.com/careers/",
    "two_sigma": "https://www.twosigma.com/careers/",
    "jane_street": "https://www.janestreet.com/join-jane-street/",
    "de_shaw": "https://www.deshaw.com/careers",
    "jump_trading": "https://www.jumptrading.com/careers/",
    "tower_research": "https://www.tower-research.com/careers",
    "hrt": "https://www.hudsonrivertrading.com/careers/",
    "akuna": "https://akunacapital.com/careers",
    "imc": "https://www.imc.com/us/careers/",
    "drw": "https://drw.com/careers/",
    "aqr": "https://www.aqr.com/About-Us/Careers",
    "bridgewater": "https://www.bridgewater.com/careers",
    "pdq": "https://www.pdqenterprises.com/careers",
    "optiver": "https://www.optiver.com/working-at-optiver/career-opportunities/",
    "flow_traders": "https://www.flowtraders.com/careers",
    "sig": "https://sig.com/careers/",
    "virtu": "https://www.virtu.com/careers/",
    "millennium": "https://www.mlp.com/careers/",
}


def get_priority_boards(max_priority: int = 2) -> list:
    """Get job boards up to a certain priority level (lower = higher priority)."""
    return [
        board for board in JOB_BOARDS.values()
        if board["priority"] <= max_priority
    ]


def get_all_search_urls() -> list:
    """Get all job board URLs for searching."""
    return [board["url"] for board in JOB_BOARDS.values()]
