import json
import os
from dotenv import load_dotenv

from fastapi import FastAPI, HTTPException, Path
import requests
import uvicorn
from scraper import Scraper  # Ensure scraper.py is in the same directory


load_dotenv()


def save_to_file(data, gstin):
    filename = f"{gstin}.json"
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def get_cached_or_scrape(gstin):
    filename = f"{gstin}.json"

    if os.path.exists(filename):
        with open(filename) as f:
            return json.load(f)

    return None


# Initialize the FastAPI app
app = FastAPI(
    title="GSTIN Scraper API",
    description="An API to fetch and parse GSTIN details.",
    version="1.0.0"
)


@app.get("/api/v1/gstin/{gstin}", summary="Fetch GSTIN Details")
def get_gstin(gstin: str = Path(..., title="The GSTIN to lookup",
                                min_length=15, max_length=15)):

    BASE_URL = os.getenv("GST_BASE_URL")
    USER_AGENT = os.getenv("USER_AGENT")
    url = f"{BASE_URL}/{gstin}"
    headers = {
        "User-Agent": USER_AGENT
    }

    # Handle the external HTTP request
    try:
        cache = get_cached_or_scrape(gstin=gstin)
        if cache is not None:
            print("Cache returned")
            return cache
        res = requests.get(url, headers=headers)
    except requests.RequestException as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to connect to upstream server: {str(e)}")

    if res.status_code != 200:
        raise HTTPException(
            status_code=res.status_code,
            detail="Failed to fetch GST data from the source."
        )

    # Parse the data using your Scraper class
    try:
        scraper = Scraper(res.text)

        result = {
            "status": "success",
            "status_code": 200,
            "message": "GSTIN FOUND",
            "gstin": gstin,
            "gstin_details": {
                "trade_name": scraper.get_trade_and_legal_name("Trade Name"),
                "legal_name": scraper.get_trade_and_legal_name("Legal Name"),
                "registration_status": scraper.get_registration_status(),
                "registration_date": scraper.get_paired_p_value(
                    "Registration Date"),
                "place_of_business": scraper.get_paired_p_value(
                    "Place of Business"),
                "e_invoice_mandatory": scraper.get_paired_p_value("E-Invoice"),
                "central_jurisdiction": scraper.get_paired_p_value(
                    "Central Jurisdiction"),
                "state_jurisdiction": scraper.get_paired_p_value(
                    "State Jurisdiction"),
            },
            "hsn/sac": scraper.get_hsn_sac(),
            "business_owners": scraper.get_business_owners(),
            "other_gstin": scraper.get_other_gstin(),
            "fillingFreq": scraper.get_return_periodicity(),
            "returns": scraper.get_returns()
        }
        save_to_file(data=result, gstin=gstin)

        return result

    except Exception as e:
        # Catch scraping/parsing errors if the HTML structure changes
        raise HTTPException(
            status_code=500, detail=f"Error parsing scraped data: {str(e)}")


if __name__ == "__main__":
    # Run the server on port 8000
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
