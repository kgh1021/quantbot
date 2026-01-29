# QuantBot 📈

AI-Powered Job Search for Quantitative Finance & Financial Engineering careers.

Uses Anthropic's Claude API with real-time web search to find current job listings.

## Setup

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Set your API key:**
   ```bash
   export ANTHROPIC_API_KEY="your-api-key-here"
   ```
   
   Get your API key from: https://console.anthropic.com/

## Usage

### Interactive Mode (default)
```bash
python quant_job_bot.py
```
This launches a menu-driven interface where you can select roles, locations, and filters.

### Command Line Arguments
```bash
# Search for a specific role
python quant_job_bot.py -r "Quantitative Analyst"

# Role + location
python quant_job_bot.py -r "Quant Developer" -l "New York"

# Full search with all options
python quant_job_bot.py -r "Risk Quant" -l "London" -e senior -k "Python ML"

# Output as JSON
python quant_job_bot.py -r "Financial Engineer" --json
```

### Available Options
| Flag | Description |
|------|-------------|
| `-r, --role` | Job role to search for |
| `-l, --location` | Location (city name or "Remote") |
| `-e, --experience` | Level: `any`, `entry`, `mid`, `senior`, `lead` |
| `-k, --keywords` | Additional keywords (e.g., "Python, Options") |
| `-i, --interactive` | Force interactive mode |
| `--json` | Output raw JSON results |

### Pre-configured Roles
- Quantitative Analyst
- Quantitative Researcher
- Quantitative Developer
- Financial Engineer
- Quantitative Strategist
- Algorithmic Trader
- Risk Quant
- Derivatives Quant
- Portfolio Manager - Quantitative
- Machine Learning Engineer - Finance

## Using as a Library

```python
from quant_job_bot import QuantJobBot

bot = QuantJobBot()  # Uses ANTHROPIC_API_KEY env var
# or
bot = QuantJobBot(api_key="your-key")

results = bot.search_jobs(
    role="Quantitative Analyst",
    location="New York",
    experience="mid",
    keywords="Python"
)

# Results structure:
# {
#     "jobs": [
#         {
#             "title": "...",
#             "company": "...",
#             "location": "...",
#             "description": "...",
#             "requirements": ["...", "..."],
#             "url": "...",
#             "salary": "...",
#             "posted": "..."
#         }
#     ],
#     "search_summary": "..."
# }

# Pretty print results
bot.display_results(results)
```

## Notes

- Searches typically take 15-30 seconds as Claude performs real-time web searches
- Results depend on current job postings available on the web
- The API key must have access to web search features
