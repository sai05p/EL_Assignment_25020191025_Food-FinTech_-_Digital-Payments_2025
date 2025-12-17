# pyright: reportMissingModuleSource=false
import yt_dlp
import pandas as pd
import logging
import os

# --- CONFIGURATION ---
OUTPUT_FILE = "../dataset.csv"  # Save in parent directory
LOG_FILE = "scraping.log"
MIN_DURATION = 1200  # 20 minutes in seconds

# 1. Setup Logging (Added force=True to fix the no-logging issue)
# This ensures our config overrides any default logger settings from other libraries
logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    force=True 
)

# Also add a console handler so you see logs in the terminal
console = logging.StreamHandler()
console.setLevel(logging.INFO)
formatter = logging.Formatter('%(levelname)s: %(message)s')
console.setFormatter(formatter)
logging.getLogger('').addHandler(console)

def get_video_metadata(queries):
    """
    Scrapes metadata for videos matching the queries using yt-dlp.
    """
    results = []
    
    # yt-dlp options
    ydl_opts = {
        'extract_flat': True, # FAST: Just get metadata, don't download video
        'dump_single_json': True,
        'ignoreerrors': True,
        'quiet': True,
        # We manually filter duration later to avoid 'match_filter' dropping entries silently
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        for query in queries:
            logging.info(f"Processing query: '{query}'...")
            
            try:
                # Search 50 items per query to ensure we find enough long videos
                search_query = f"ytsearch50:{query}" 
                info = ydl.extract_info(search_query, download=False)
                
                if 'entries' in info:
                    for entry in info['entries']:
                        if not entry: continue

                        # 2. Manual Duration Filter
                        # yt-dlp flat extraction sometimes returns duration as None, so we check carefully
                        duration = entry.get('duration')
                        if duration is None or duration < MIN_DURATION:
                            continue

                        # [cite_start]Extract fields required by assignment [cite: 28-40]
                        video_data = {
                            "Source Platform": "YouTube",
                            "Content Type": "Interview/Podcast", 
                            "Episode / Video Title": entry.get('title'),
                            "Guest / Startup Name": entry.get('channel'), 
                            "Industry / Sector": "Technology Start-ups (AI/SaaS)",
                            "Description Snippet": (entry.get('title') or "") + " - " + (entry.get('description') or "")[:50],
                            "Release Date": entry.get('upload_date'), 
                            "Duration (s)": duration,
                            "URL": entry.get('url') if entry.get('url') else entry.get('webpage_url'),
                            "Country Relevance": "India"
                        }
                        
                        # Avoid adding duplicates immediately if possible
                        if video_data['URL'] not in [r['URL'] for r in results]:
                            results.append(video_data)
                            
            except Exception as e:
                logging.error(f"Error processing {query}: {e}")

    return results

def clean_and_save(data):
    """
    Creates a DataFrame, removes duplicates, and saves to CSV.
    """
    if not data:
        logging.error("No data found! Check your internet or search queries.")
        return

    # 3. FIXED: Direct DataFrame creation (Simpler and less error-prone)
    df = pd.DataFrame(data)
    
    # Ensure uniqueness by URL
    initial_count = len(df)
    df.drop_duplicates(subset=['URL'], inplace=True)
    final_count = len(df)
    
    logging.info(f"Process complete. Dropped {initial_count - final_count} duplicates.")
    
    # Save to CSV
    try:
        df.to_csv(OUTPUT_FILE, index=False)
        logging.info(f"SUCCESS! Saved {final_count} unique entries to {OUTPUT_FILE}")
        print(f"\n[DONE] Dataset created with {final_count} rows: {os.path.abspath(OUTPUT_FILE)}")
    except Exception as e:
        logging.error(f"Failed to save CSV: {e}")

if __name__ == "__main__":
    # Expanded queries to ensure we hit the 50 mark
    search_queries = [
        "Indian FinTech podcast",
        "UPI payments podcast India",
        "Digital payments startup India interview",
        "Razorpay founders podcast",
        "PhonePe fintech interview",
        "Paytm founder podcast",
        "Indian banking fintech podcast",
        "FinTech India startup podcast",
        "Nikhil Kamath FinTech podcast",
        "Indian VC FinTech discussion"
    ]
    
    print("Starting scraper... check 'scraping.log' for details.")
    scraped_data = get_video_metadata(search_queries)
    clean_and_save(scraped_data)