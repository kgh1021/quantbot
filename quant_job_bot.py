#!/usr/bin/env python3
"""
QuantBot - AI-Powered Job Search for Quantitative Finance & Financial Engineering
Uses Anthropic's Claude API with web search to find current job listings.
"""

import anthropic
import json
import re
import time
from typing import Optional


class QuantJobBot:
    """Job search bot for quantitative finance positions."""
    
    ROLE_OPTIONS = [
        "Quantitative Analyst",
        "Quantitative Researcher", 
        "Quantitative Developer",
        "Financial Engineer",
        "Quantitative Strategist",
        "Algorithmic Trader",
        "Risk Quant",
        "Derivatives Quant",
        "Portfolio Manager - Quantitative",
        "Machine Learning Engineer - Finance"
    ]
    
    EXPERIENCE_LEVELS = {
        "any": "Any Level",
        "entry": "Entry Level / New Grad",
        "mid": "Mid Level (2-5 years)",
        "senior": "Senior (5+ years)",
        "lead": "Lead / Principal"
    }

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize the bot with Anthropic client.
        
        Args:
            api_key: Anthropic API key. If None, uses ANTHROPIC_API_KEY env var.
        """
        self.client = anthropic.Anthropic(api_key=api_key) if api_key else anthropic.Anthropic()
    
    def search_jobs(
        self,
        role: str = "Quantitative Analyst",
        location: str = "",
        experience: str = "any",
        keywords: str = ""
    ) -> dict:
        """
        Search for jobs using Claude with web search.
        
        Args:
            role: Job role/title to search for
            location: Geographic location or "Remote"
            experience: Experience level (any, entry, mid, senior, lead)
            keywords: Additional search keywords
            
        Returns:
            Dictionary with 'jobs' list and 'search_summary'
        """
        # Build search query
        location_query = f" in {location}" if location else ""
        experience_query = f" {self.EXPERIENCE_LEVELS.get(experience, '')}" if experience != "any" else ""
        keywords_query = f" {keywords}" if keywords else ""
        
        search_query = f"{role}{experience_query} jobs{location_query}{keywords_query} hiring 2024 2025"
        
        print(f"\n🔍 Searching: {search_query}\n")
        print("⏳ This may take 15-30 seconds...\n")
        
        prompt = f"""Search for current job openings for: "{search_query}"

Find real, current job listings from company career pages, LinkedIn, Indeed, Glassdoor, or other job boards. For each job found, extract:
- Job title
- Company name
- Location (or "Remote" if applicable)
- Brief description of the role (2-3 sentences)
- Key requirements (3-5 bullet points)
- Application URL if available

Return the results as a JSON array with this structure:
{{
  "jobs": [
    {{
      "title": "Job Title",
      "company": "Company Name",
      "location": "City, State or Remote",
      "description": "Brief role description",
      "requirements": ["req1", "req2", "req3"],
      "url": "application URL or null",
      "salary": "salary range if mentioned or null",
      "posted": "posting date if available or null"
    }}
  ],
  "search_summary": "Brief summary of the job market for this role"
}}

Return ONLY the JSON, no other text."""

        max_retries = 3
        retry_delay = 60  # seconds to wait on rate limit

        for attempt in range(max_retries):
            try:
                response = self.client.messages.create(
                    model="claude-sonnet-4-20250514",
                    max_tokens=4000,
                    tools=[{
                        "type": "web_search_20250305",
                        "name": "web_search"
                    }],
                    messages=[{"role": "user", "content": prompt}]
                )

                # Extract text from response
                result_text = ""
                for block in response.content:
                    if hasattr(block, 'text'):
                        result_text += block.text

                # Parse JSON from response
                json_match = re.search(r'\{[\s\S]*\}', result_text)
                if json_match:
                    return json.loads(json_match.group())
                else:
                    return {"jobs": [], "search_summary": "Could not parse results", "error": "No JSON found in response"}

            except anthropic.RateLimitError as e:
                if attempt < max_retries - 1:
                    print(f"⚠️  Rate limit hit. Waiting {retry_delay} seconds before retry ({attempt + 1}/{max_retries})...")
                    time.sleep(retry_delay)
                    retry_delay *= 2  # exponential backoff
                else:
                    return {"jobs": [], "search_summary": "", "error": f"Rate limit exceeded. Please wait a minute and try again."}

            except Exception as e:
                return {"jobs": [], "search_summary": "", "error": str(e)}
    
    def display_results(self, results: dict) -> None:
        """Pretty print job search results."""
        if "error" in results:
            print(f"❌ Error: {results['error']}")
            return
        
        jobs = results.get("jobs", [])
        summary = results.get("search_summary", "")
        
        if summary:
            print(f"📊 {summary}\n")
        
        if not jobs:
            print("No jobs found. Try broadening your search criteria.")
            return
        
        print(f"{'═' * 60}")
        print(f"  Found {len(jobs)} Opportunities")
        print(f"{'═' * 60}\n")
        
        for i, job in enumerate(jobs, 1):
            print(f"┌{'─' * 58}┐")
            print(f"│ {i}. {job.get('title', 'N/A')[:54]:<54} │")
            print(f"├{'─' * 58}┤")
            print(f"│  🏢 {job.get('company', 'N/A'):<52} │")
            print(f"│  📍 {job.get('location', 'N/A'):<52} │")
            
            if job.get('salary'):
                print(f"│  💰 {job['salary']:<52} │")
            if job.get('posted'):
                print(f"│  📅 {job['posted']:<52} │")
            
            print(f"├{'─' * 58}┤")
            
            # Description (word wrap)
            desc = job.get('description', 'No description available')
            words = desc.split()
            line = "│  "
            for word in words:
                if len(line) + len(word) + 1 > 57:
                    print(f"{line:<59}│")
                    line = "│  " + word + " "
                else:
                    line += word + " "
            if line.strip() != "│":
                print(f"{line:<59}│")
            
            # Requirements
            reqs = job.get('requirements', [])
            if reqs:
                print(f"├{'─' * 58}┤")
                print(f"│  Requirements:{' ' * 43}│")
                for req in reqs[:5]:
                    req_text = f"  • {req}"[:55]
                    print(f"│  {req_text:<55}│")
            
            # URL
            if job.get('url'):
                print(f"├{'─' * 58}┤")
                url = job['url'][:54]
                print(f"│  🔗 {url:<52} │")
            
            print(f"└{'─' * 58}┘\n")


def interactive_mode():
    """Run the bot in interactive CLI mode."""
    print("""
    ╔═══════════════════════════════════════════════════════════╗
    ║                                                           ║
    ║   📈  QuantBot - Quant Finance Job Search                 ║
    ║   ─────────────────────────────────────────────────────   ║
    ║   AI-Powered Search for Quantitative Finance Careers      ║
    ║                                                           ║
    ╚═══════════════════════════════════════════════════════════╝
    """)
    
    bot = QuantJobBot()
    
    while True:
        print("\n" + "─" * 60)
        print("Available Roles:")
        for i, role in enumerate(bot.ROLE_OPTIONS, 1):
            print(f"  {i:2}. {role}")
        
        print("\nEnter role number (or 'q' to quit): ", end="")
        choice = input().strip()
        
        if choice.lower() == 'q':
            print("\n👋 Goodbye!\n")
            break
        
        try:
            role_idx = int(choice) - 1
            if 0 <= role_idx < len(bot.ROLE_OPTIONS):
                role = bot.ROLE_OPTIONS[role_idx]
            else:
                print("Invalid selection. Using default.")
                role = bot.ROLE_OPTIONS[0]
        except ValueError:
            role = choice if choice else bot.ROLE_OPTIONS[0]
        
        print(f"\nLocation (e.g., 'New York', 'London', 'Remote', or press Enter for any): ", end="")
        location = input().strip()
        
        print("\nExperience Level:")
        for key, value in bot.EXPERIENCE_LEVELS.items():
            print(f"  {key}: {value}")
        print("Enter level (any/entry/mid/senior/lead): ", end="")
        experience = input().strip() or "any"
        
        print("\nAdditional keywords (e.g., 'Python, ML, Options', or press Enter to skip): ", end="")
        keywords = input().strip()
        
        # Perform search
        results = bot.search_jobs(
            role=role,
            location=location,
            experience=experience,
            keywords=keywords
        )
        
        # Display results
        bot.display_results(results)
        
        print("\n" + "─" * 60)
        print("Press Enter to search again, or 'q' to quit: ", end="")
        if input().strip().lower() == 'q':
            print("\n👋 Goodbye!\n")
            break


def main():
    """Main entry point - can be used for single searches or interactive mode."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="QuantBot - AI-Powered Job Search for Quantitative Finance",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python quant_job_bot.py                                    # Interactive mode
  python quant_job_bot.py -r "Quantitative Analyst"          # Search specific role
  python quant_job_bot.py -r "Quant Developer" -l "New York" # Role + location
  python quant_job_bot.py -r "Risk Quant" -e senior -k "Python ML"
        """
    )
    
    parser.add_argument("-r", "--role", help="Job role to search for")
    parser.add_argument("-l", "--location", default="", help="Location (city or 'Remote')")
    parser.add_argument("-e", "--experience", default="any", 
                        choices=["any", "entry", "mid", "senior", "lead"],
                        help="Experience level")
    parser.add_argument("-k", "--keywords", default="", help="Additional search keywords")
    parser.add_argument("-i", "--interactive", action="store_true", help="Run in interactive mode")
    parser.add_argument("--json", action="store_true", help="Output raw JSON results")
    
    args = parser.parse_args()
    
    # If no role specified and not explicitly interactive, run interactive mode
    if not args.role and not args.interactive:
        interactive_mode()
        return
    
    if args.interactive:
        interactive_mode()
        return
    
    # Single search mode
    bot = QuantJobBot()
    results = bot.search_jobs(
        role=args.role,
        location=args.location,
        experience=args.experience,
        keywords=args.keywords
    )
    
    if args.json:
        print(json.dumps(results, indent=2))
    else:
        bot.display_results(results)


if __name__ == "__main__":
    main()
