import os
import uuid
from jinaai import JinaAI

def scrape_website(url, api_key=None):
    """Scrape a website using Jina AI Reader and return extracted text."""
    if api_key is None:
        api_key = os.environ.get('JINA_API_KEY')
    if not api_key:
        raise ValueError("JINA_API_KEY not set")
    
    jina = JinaAI(api_key=api_key)
    try:
        result = jina.reader.get(url)
        # The result structure may vary; we assume it contains 'data' with 'content'
        # According to Jina AI docs, the response includes a 'data' field with list of items.
        # We'll extract text from each item.
        if isinstance(result, dict) and 'data' in result:
            items = result['data']
            texts = []
            for item in items:
                # item may have 'content' or 'text'
                content = item.get('content') or item.get('text') or ''
                if content:
                    texts.append(content)
            full_text = '\n\n'.join(texts)
            return full_text
        else:
            # fallback: convert result to string
            return str(result)
    except Exception as e:
        # Log error and return None
        print(f"Jina AI scraping failed for {url}: {e}")
        return None
